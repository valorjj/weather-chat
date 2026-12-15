"""제보 작업 큐(Redis Stream) · 결과 상태 · Pub/Sub (ADR-174·175).

웹은 `JobQueue.enqueue`로 넣고 구독 루프(`run_event_listener`)로 결과를 받는다.
워커(app/worker.py)는
같은 클래스의 읽기·확인·발행 메서드를 쓴다. Redis 에는 마스킹된 본문만 들어간다.

키:
  wc:jobs:report      Stream(소비자 그룹 harness). 미처리 = 대기 + 처리 중(XACK+XDEL 전까지) = XLEN
  wc:job:{id}         Hash(session_id·status·attempts·payload), TTL 10분 — 폴링·재처리 체크포인트
  wc:worker:alive     워커 생존 신호(짧은 TTL, 워커가 주기 갱신)
  wc:events           Pub/Sub 채널(결과 이벤트)
"""

import asyncio
import json
import logging
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable

from redis.exceptions import ResponseError

from app.config import Settings

logger = logging.getLogger(__name__)

STREAM = "wc:jobs:report"
GROUP = "harness"
ALIVE_KEY = "wc:worker:alive"
EVENTS = "wc:events"
JOB_TTL = 600  # 결과·상태 보관 10분
STREAM_MAXLEN = 1000  # 상한(역압 24건이 먼저 막으므로 평소엔 닿지 않는다)
MAX_ATTEMPTS = 3  # 같은 작업을 이만큼 시도하고도 못 끝내면 실패 처리(독 메시지 방지)


def job_key(job_id: str) -> str:
    return f"wc:job:{job_id}"


class JobQueue:
    def __init__(self, redis, settings: Settings) -> None:
        self._r = redis
        self._s = settings

    # ---- 웹 쪽 ----
    async def worker_alive(self) -> bool:
        return bool(await self._r.exists(ALIVE_KEY))

    async def depth(self) -> int:
        """미처리 작업 수(대기 + 처리 중)."""
        return int(await self._r.xlen(STREAM))

    async def enqueue(self, job_id: str, session_id: str, job: dict) -> int:
        """상태를 먼저 만들고 스트림에 넣는다. 넣은 뒤의 미처리 수(= 내 대기 순번)를 돌려준다."""
        key = job_key(job_id)
        pipe = self._r.pipeline()
        pipe.hset(key, mapping={"session_id": session_id, "status": "queued", "attempts": 0})
        pipe.expire(key, JOB_TTL)
        await pipe.execute()
        await self._r.xadd(
            STREAM,
            {"job_id": job_id, "data": json.dumps(job, ensure_ascii=False)},
            maxlen=STREAM_MAXLEN,
            approximate=True,
        )
        return await self.depth()

    async def get_state(self, job_id: str) -> dict | None:
        raw = await self._r.hgetall(job_key(job_id))
        if not raw:
            return None
        out = {"session_id": raw.get("session_id"), "status": raw.get("status", "queued")}
        if raw.get("payload"):
            out["payload"] = json.loads(raw["payload"])
        return out

    # ---- 워커 쪽 ----
    async def ensure_group(self) -> None:
        try:
            await self._r.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def set_alive(self, ttl: int) -> None:
        await self._r.set(ALIVE_KEY, str(int(time.time())), ex=ttl)

    async def clear_alive(self) -> None:
        await self._r.delete(ALIVE_KEY)

    async def read_new(self, consumer: str, count: int, block_ms: int) -> list[tuple[str, dict]]:
        res = await self._r.xreadgroup(GROUP, consumer, {STREAM: ">"}, count=count, block=block_ms)
        return [(mid, fields) for _stream, entries in (res or []) for mid, fields in entries]

    async def reclaim(
        self, consumer: str, min_idle_ms: int, count: int = 16
    ) -> list[tuple[str, dict]]:
        """다른(죽은) 소비자가 확인하지 못한 오래된 작업을 내 것으로 가져온다(XAUTOCLAIM)."""
        out: list[tuple[str, dict]] = []
        start = "0-0"
        while True:
            res = await self._r.xautoclaim(
                STREAM, GROUP, consumer, min_idle_time=min_idle_ms, start_id=start, count=count
            )
            start, entries = res[0], res[1]
            out.extend((mid, fields) for mid, fields in entries if fields)
            if start in ("0-0", b"0-0") or not entries:
                return out

    async def ack(self, msg_id: str) -> None:
        pipe = self._r.pipeline()
        pipe.xack(STREAM, GROUP, msg_id)
        pipe.xdel(STREAM, msg_id)
        await pipe.execute()

    async def drop_consumer(self, consumer: str) -> None:
        try:
            await self._r.xgroup_delconsumer(STREAM, GROUP, consumer)
        except ResponseError:
            pass

    async def bump_attempts(self, job_id: str) -> int:
        key = job_key(job_id)
        n = await self._r.hincrby(key, "attempts", 1)
        await self._r.expire(key, JOB_TTL)
        return int(n)

    async def save_state(
        self, job_id: str, status: str, payload: dict | None = None, session_id: str | None = None
    ) -> None:
        key = job_key(job_id)
        fields = {"status": status}
        if payload is not None:
            fields["payload"] = json.dumps(payload, ensure_ascii=False)
        if session_id is not None:
            fields["session_id"] = session_id
        pipe = self._r.pipeline()
        pipe.hset(key, mapping=fields)
        pipe.expire(key, JOB_TTL)
        await pipe.execute()

    async def publish(self, event: dict) -> None:
        await self._r.publish(EVENTS, json.dumps(event, ensure_ascii=False))


# ---- 웹: 결과 이벤트 구독 ----
class _Seen:
    """최근 처리한 job_id(재발행으로 같은 이벤트가 두 번 와도 한 번만 처리)."""

    def __init__(self, cap: int = 512) -> None:
        self._d: OrderedDict[str, None] = OrderedDict()
        self._cap = cap

    def add(self, job_id: str) -> bool:
        """처음 보는 값이면 True."""
        if job_id in self._d:
            return False
        self._d[job_id] = None
        if len(self._d) > self._cap:
            self._d.popitem(last=False)
        return True


Handler = Callable[[dict], Awaitable[None]]


async def run_event_listener(redis, handler: Handler, *, retry_seconds: float = 1.0) -> None:
    """`wc:events` 를 구독해 이벤트마다 handler 를 부른다. 연결이 끊기면 다시 연결한다.

    구독이 끊긴 사이의 이벤트는 놓칠 수 있다 — 클라이언트의 폴링 경로가 메운다.
    """
    seen = _Seen()
    delay = retry_seconds
    while True:
        pubsub = redis.pubsub()
        try:
            await pubsub.subscribe(EVENTS)
            delay = retry_seconds
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if msg is None:
                    continue
                try:
                    event = json.loads(msg["data"])
                    job_id = event.get("job_id")
                    if not isinstance(job_id, str) or not seen.add(job_id):
                        continue
                    await handler(event)
                except Exception:
                    logger.exception("제보 결과 이벤트 처리 실패")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("제보 결과 구독 끊김(%s) — %.0f초 뒤 재연결", type(exc).__name__, delay)
        finally:
            try:
                await pubsub.aclose()
            except Exception:
                pass
        await asyncio.sleep(delay)
        delay = min(delay * 2, 10.0)

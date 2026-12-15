"""제보 워커 (ADR-174·175): `python -m app.worker`.

Redis Stream `wc:jobs:report` 에서 작업을 꺼내(동시 최대 VLLM_MAX_CONCURRENCY) 기존 하네스로
정리하고 저장·보상·집계까지 마친 뒤, 결과를 `wc:job:{id}` 에 두고 `wc:events` 로 알린다.
그 다음 XACK+XDEL. 죽었다 뜨면 확인하지 못한 오래된 작업을 XAUTOCLAIM 으로 다시 처리한다
(같은 작업은 job_id 로 중복 저장·중복 보상이 막힌다). SIGTERM 이면 진행 중 작업을 마치고 끝난다.
LLMHarnessProvider·MockLLMProvider 는 웹과 같은 `build_provider` 로 만든다(오프라인 개발 가능).
"""

import asyncio
import contextlib
import json
import logging
import os
import signal
import time

from redis.exceptions import ResponseError

from app import metrics
from app.api.collection import CollectionService
from app.config import Settings
from app.harness.providers import build_provider
from app.nickname import load_or_create_secret
from app.reportflow import ReportJob, process_report
from app.reportjobs import MAX_ATTEMPTS, JobQueue
from app.store import CollectionRepo, SqliteReportRepo, build_realtime_store

logger = logging.getLogger(__name__)

STARTUP_RECLAIM_IDLE_MS = 10_000  # 시작 때: 이전 워커가 남긴 것(직전 종료분 포함)
PERIODIC_RECLAIM_IDLE_MS = 60_000  # 평소: 살아 있는 소비자의 처리 중 작업을 가로채지 않도록 넉넉히
RECLAIM_EVERY_SECONDS = 30.0
RETRY_PAUSE_SECONDS = 1.0


class Worker:
    def __init__(self, settings: Settings, redis, repo, store, collection, provider, clock=None):
        self.settings = settings
        self.q = JobQueue(redis, settings)
        self.repo = repo  # process_report 가 읽는 이름들(웹 app.state 와 같다)
        self.store = store
        self.collection = collection
        self.provider = provider
        self.clock = clock or (lambda: int(time.time()))
        self.consumer = f"worker-{os.getpid()}"
        self.concurrency = settings.VLLM_MAX_CONCURRENCY
        self._sem = asyncio.Semaphore(self.concurrency)
        self._tasks: set[asyncio.Task] = set()

    # ---- 작업 하나 ----
    async def handle(self, msg_id: str, fields: dict) -> None:
        """작업 하나를 끝까지 처리하고 ACK 한다. 끝내지 못하면 ACK 하지 않아 재처리 대상이 된다."""
        job_id = fields.get("job_id")
        try:
            data = json.loads(fields["data"])
            job = ReportJob.from_dict(data)
        except Exception:
            logger.exception("제보 작업 형식 오류 — 버림")
            await self.q.ack(msg_id)
            return

        while True:
            state = await self.q.get_state(job_id)
            status = state["status"] if state else "queued"
            if status == "failed":  # 이미 실패로 끝난 작업의 재배달
                await self.q.ack(msg_id)
                return
            if status == "done":  # 결과는 있는데 확인 전에 죽음: 다시 알리고 확인만
                await self.q.publish(_event(job_id, "done", state["payload"]))
                await self.q.ack(msg_id)
                return
            attempts = await self.q.bump_attempts(job_id)
            if attempts > MAX_ATTEMPTS:
                logger.error("제보 작업 %d회 시도 실패 — 포기", MAX_ATTEMPTS)
                await self.q.save_state(job_id, "failed", session_id=job.session_id)
                await self.q.publish(
                    {"job_id": job_id, "status": "failed", "session_id": job.session_id}
                )
                await self.q.ack(msg_id)
                return
            if attempts == 1:
                waited = time.time() - data["enqueued_ms"] / 1000
                metrics.QUEUE_WAIT_SECONDS.observe(max(waited, 0.0))
            resume = (
                {"stage": status, "payload": state["payload"]}
                if state and status in ("saved", "rewarded")
                else None
            )

            async def checkpoint(stage: str, payload: dict) -> None:
                await self.q.save_state(job_id, stage, payload, session_id=job.session_id)

            try:
                payload = await process_report(self, job, resume=resume, checkpoint=checkpoint)
                await self.q.save_state(job_id, "done", payload, session_id=job.session_id)
                await self.q.publish(_event(job_id, "done", payload))
                await self.q.ack(msg_id)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("제보 작업 처리 실패(시도 %d/%d)", attempts, MAX_ATTEMPTS)
                await asyncio.sleep(RETRY_PAUSE_SECONDS)
                continue
            metrics.REPORT_E2E_SECONDS.observe(max(time.time() - data["enqueued_ms"] / 1000, 0.0))
            return

    async def _run_one(self, msg_id: str, fields: dict) -> None:
        async with self._sem:
            try:
                await self.handle(msg_id, fields)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("제보 작업 처리 중 예기치 못한 오류")  # 확인 안 함 → 재처리

    def _spawn(self, entries: list[tuple[str, dict]]) -> None:
        for msg_id, fields in entries:
            t = asyncio.create_task(self._run_one(msg_id, fields))
            self._tasks.add(t)
            t.add_done_callback(self._tasks.discard)

    # ---- 주기 작업 ----
    async def reclaim(self, min_idle_ms: int) -> int:
        entries = await self.q.reclaim(self.consumer, min_idle_ms)
        if entries:
            logger.info("확인되지 않은 오래된 제보 작업 %d건 회수", len(entries))
            self._spawn(entries)
        return len(entries)

    async def _housekeeping(self, stop: asyncio.Event) -> None:
        """생존 신호 갱신(TTL 의 1/3 주기) · 큐 깊이 Gauge · 주기적 회수."""
        ttl = self.settings.REPORT_WORKER_ALIVE_SECONDS
        last_reclaim = time.monotonic()
        while not stop.is_set():
            try:
                await self.q.set_alive(ttl)
                metrics.QUEUE_DEPTH.set(await self.q.depth())
                if time.monotonic() - last_reclaim >= RECLAIM_EVERY_SECONDS:
                    last_reclaim = time.monotonic()
                    await self.reclaim(PERIODIC_RECLAIM_IDLE_MS)
            except Exception:
                logger.warning("워커 주기 작업 실패", exc_info=True)
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=ttl / 3)

    # ---- 본 루프 ----
    async def run(self, stop: asyncio.Event) -> None:
        await self.q.ensure_group()
        await self.reclaim(STARTUP_RECLAIM_IDLE_MS)
        housekeeping = asyncio.create_task(self._housekeeping(stop))
        logger.info("제보 워커 시작(%s, 동시 %d)", self.consumer, self.concurrency)
        try:
            while not stop.is_set():
                free = self.concurrency - len(self._tasks)
                if free <= 0:
                    await asyncio.wait(self._tasks, return_when=asyncio.FIRST_COMPLETED)
                    continue
                try:
                    entries = await self.q.read_new(self.consumer, free, block_ms=1000)
                except ResponseError as exc:
                    if "NOGROUP" in str(exc):  # 스트림이 지워졌다면 그룹을 다시 만든다
                        await self.q.ensure_group()
                    else:
                        logger.warning("작업 읽기 실패", exc_info=True)
                        await asyncio.sleep(1)
                    continue
                except Exception:
                    logger.warning("Redis 읽기 실패 — 재시도", exc_info=True)
                    await asyncio.sleep(1)
                    continue
                self._spawn(entries)
        finally:
            # 종료: 생존 신호를 먼저 지워(웹이 직접 처리하게) 진행 중 작업을 마친다
            with contextlib.suppress(Exception):
                await self.q.clear_alive()
            housekeeping.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await housekeeping
            if self._tasks:
                logger.info("진행 중 제보 작업 %d건을 마치고 종료", len(self._tasks))
                await asyncio.gather(*self._tasks, return_exceptions=True)
            with contextlib.suppress(Exception):
                await self.q.drop_consumer(self.consumer)
            logger.info("제보 워커 종료")


def _event(job_id: str, status: str, payload: dict) -> dict:
    keep = ("session_id", "region", "report_id", "result", "is_fallback", "reward", "recent")
    return {"job_id": job_id, "status": status, **{k: payload.get(k) for k in keep}}


async def amain() -> None:
    settings = Settings()
    store = build_realtime_store(settings)
    repo = SqliteReportRepo(settings.SQLITE_PATH)
    collection_repo = CollectionRepo(settings.SQLITE_PATH)
    secret = load_or_create_secret(settings.NICKNAME_TAG_SECRET, settings.NICKNAME_TAG_SECRET_PATH)
    collection = CollectionService(settings, collection_repo, secret)
    provider = build_provider(settings)
    stop_metrics = metrics.start_metrics_server(settings.WORKER_METRICS_PORT, settings.METRICS_HOST)
    worker = Worker(settings, store.redis, repo, store, collection, provider)

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    try:
        await worker.run(stop)
    finally:
        if stop_metrics is not None:
            stop_metrics()
        closer = getattr(provider, "aclose", None)
        if closer is not None:
            await closer()
        await store.aclose()
        collection_repo.close()
        repo.close()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    asyncio.run(amain())


if __name__ == "__main__":
    main()

"""제보 비동기 처리(ADR-174·175): 큐 넣기·역압·워커 부재 폴백·워커 처리·중복 방지·구독→WS·폴링."""

import asyncio
import json
import secrets
import uuid

import pytest
from fakeredis import FakeServer
from fakeredis import aioredis as fake_aioredis
from fastapi.testclient import TestClient

from app import metrics
from app.api.collection import CollectionService
from app.config import Settings
from app.harness.providers.mock import MockLLMProvider
from app.main import create_app
from app.regions import DEFAULT_PLACE_ID
from app.reportjobs import ALIVE_KEY, EVENTS, GROUP, STREAM, JobQueue, job_key
from app.store import CollectionRepo, SqliteReportRepo
from app.store.realtime import RedisRealtimeStore
from app.worker import Worker

T0 = 1_800_000_000
KEY = secrets.token_urlsafe(32)


class FakeBroadcaster:
    def __init__(self):
        self.messages: list[dict] = []

    async def broadcast(self, message: dict) -> None:
        self.messages.append(message)


@pytest.fixture
def settings(tmp_path):
    return Settings(
        _env_file=None,
        USE_FAKE_REDIS=True,
        SQLITE_PATH=tmp_path / "t.db",
        BOARD_REFRESH_SECONDS=0,
    )


@pytest.fixture
def server():
    return FakeServer()


@pytest.fixture
def client(settings, server, monkeypatch):
    """웹 앱의 Redis 와 워커의 Redis 가 같은 FakeServer 를 본다."""

    def build(s):
        return RedisRealtimeStore(fake_aioredis.FakeRedis(server=server, decode_responses=True), s)

    monkeypatch.setattr("app.main.build_realtime_store", build)
    app = create_app(settings)
    app.state.clock = lambda: T0
    with TestClient(app) as c:
        yield c


def sid() -> dict:
    return {"X-Session-Id": str(uuid.uuid4())}


def body(**kw) -> dict:
    return {"nickname": "민수", "location_hint": "", "text": "비가 갑자기 와요", **kw}


def run(client, fn, *args):
    """앱의 이벤트 루프에서 코루틴 실행(FakeRedis 는 만든 루프에서만 쓴다)."""
    return client.portal.call(fn, *args)


async def _redis(server):
    return fake_aioredis.FakeRedis(server=server, decode_responses=True)


def set_alive(client, server, on=True):
    async def go():
        r = await _redis(server)
        if on:
            await r.set(ALIVE_KEY, "1", ex=15)
        else:
            await r.delete(ALIVE_KEY)

    run(client, go)


def stream_entries(client, server):
    async def go():
        r = await _redis(server)
        return await r.xrange(STREAM)

    return run(client, go)


def make_worker(client, server, settings, provider=None):
    async def go():
        r = await _redis(server)
        store = RedisRealtimeStore(r, settings)
        repo = SqliteReportRepo(settings.SQLITE_PATH)
        crepo = CollectionRepo(settings.SQLITE_PATH)
        coll = CollectionService(settings, crepo, b"test-secret")
        w = Worker(settings, r, repo, store, coll, provider or MockLLMProvider(), lambda: T0)
        await w.q.ensure_group()
        return w

    return run(client, go)


def drain(client, worker):
    """스트림의 새 작업을 모두 처리한다."""

    async def go():
        for mid, fields in await worker.q.read_new(worker.consumer, 50, 10):
            await worker.handle(mid, fields)

    run(client, go)


def path_count(path: str) -> float:
    return metrics.REGISTRY.get_sample_value("wc_report_path_total", {"path": path}) or 0.0


# ---- 웹: 큐 넣기 · 역압 · 워커 부재 ----
def test_no_worker_processes_inline_201(client, server):
    before = path_count("inline_no_worker")
    r = client.post("/api/reports", json=body(), headers=sid())
    assert r.status_code == 201
    assert r.json()["result"]["weather_mood"] == "SUDDEN_RAIN"
    assert stream_entries(client, server) == []
    assert path_count("inline_no_worker") == before + 1


def test_worker_alive_enqueues_202_with_masked_text_only(client, server):
    set_alive(client, server)
    before = path_count("async")
    h = {**sid(), "X-Collection-Key": KEY}
    r = client.post(
        "/api/reports",
        json=body(text="101동 1203호 앞인데 비가 와요", location_hint="테헤란로 12길 34"),
        headers=h,
    )
    assert r.status_code == 202
    j = r.json()
    assert len(j["job_id"]) == 32 and j["position"] == 1
    (entry,) = stream_entries(client, server)
    raw = json.dumps(entry[1], ensure_ascii=False)
    assert "1203호" not in raw and "테헤란로 12길" not in raw  # 원문 금지
    assert KEY not in raw  # 수집첩 열쇠 원문 금지(해시만)
    data = json.loads(entry[1]["data"])
    assert data["text"].count("***") >= 1 and data["key_hash"] and data["who"]
    assert path_count("async") == before + 1


def test_cooldown_and_bans_still_checked_before_queue(client, server):
    set_alive(client, server)
    h = sid()
    assert client.post("/api/reports", json=body(), headers=h).status_code == 202
    assert client.post("/api/reports", json=body(), headers=h).status_code == 429
    assert client.post("/api/reports", json=body(text="시발"), headers=sid()).status_code == 422
    assert len(stream_entries(client, server)) == 1


def test_backpressure_24_goes_inline_rules(client, server):
    set_alive(client, server)

    async def fill():
        r = await _redis(server)
        for i in range(24):
            await r.xadd(STREAM, {"job_id": f"x{i}", "data": "{}"})

    run(client, fill)
    before = path_count("inline_busy")
    r = client.post("/api/reports", json=body(), headers=sid())
    assert r.status_code == 201  # 큐에 넣지 않고 즉시 규칙 정리기
    assert r.json()["result"]["weather_mood"] == "SUDDEN_RAIN" and r.json()["is_fallback"] is False
    assert len(stream_entries(client, server)) == 24
    assert path_count("inline_busy") == before + 1


def test_23_pending_still_enqueues(client, server):
    set_alive(client, server)

    async def fill():
        r = await _redis(server)
        for i in range(23):
            await r.xadd(STREAM, {"job_id": f"x{i}", "data": "{}"})

    run(client, fill)
    r = client.post("/api/reports", json=body(), headers=sid())
    assert r.status_code == 202 and r.json()["position"] == 24


def test_redis_error_falls_back_inline(client):
    async def boom():
        raise ConnectionError("redis down")

    client.app.state.jobs.worker_alive = boom
    r = client.post("/api/reports", json=body(), headers=sid())
    assert r.status_code == 201


# ---- 워커 ----
def test_worker_processes_saves_rewards_and_publishes(client, server, settings):
    set_alive(client, server)
    h = {**sid()}
    j = client.post("/api/reports", json=body(), headers=h).json()
    w = make_worker(client, server, settings)

    async def go():
        sub = (await _redis(server)).pubsub()
        await sub.subscribe(EVENTS)
        for mid, fields in await w.q.read_new(w.consumer, 8, 10):
            await w.handle(mid, fields)
        msg = None
        for _ in range(5):
            msg = await sub.get_message(ignore_subscribe_messages=True, timeout=0.5)
            if msg:
                break
        state = await w.q.get_state(j["job_id"])
        return msg, state, await w.q._r.xlen(STREAM), await w.q._r.xpending(STREAM, GROUP)

    msg, state, left, pending = run(client, go)
    ev = json.loads(msg["data"])
    assert ev["status"] == "done" and ev["job_id"] == j["job_id"]
    assert ev["result"]["weather_mood"] == "SUDDEN_RAIN" and ev["recent"] is not None
    assert state["status"] == "done" and state["payload"]["report_id"] == ev["report_id"]
    assert left == 0 and pending["pending"] == 0  # XACK + XDEL
    # 폴링 경로: 본인만
    ok = client.get(f"/api/reports/jobs/{j['job_id']}", headers=h)
    assert ok.status_code == 200 and ok.json()["status"] == "done"
    assert ok.json()["report_id"] == ev["report_id"]
    assert client.get(f"/api/reports/jobs/{j['job_id']}", headers=sid()).status_code == 404


def test_poll_pending_unknown_and_bad_id(client, server):
    set_alive(client, server)
    h = sid()
    j = client.post("/api/reports", json=body(), headers=h).json()
    assert client.get(f"/api/reports/jobs/{j['job_id']}", headers=h).json() == {"status": "pending"}
    assert client.get(f"/api/reports/jobs/{'0' * 32}", headers=h).status_code == 404
    assert client.get("/api/reports/jobs/../x", headers=h).status_code == 404
    assert client.get(f"/api/reports/jobs/{j['job_id']}").status_code == 422  # 세션 없음


def test_duplicate_delivery_saves_once(client, server, settings):
    """같은 작업이 두 번 와도(재배달) 저장 1건·보상 1회."""
    set_alive(client, server)
    h = {**sid(), "X-Collection-Key": KEY}
    client.post("/api/reports", json=body(), headers=h)
    w = make_worker(client, server, settings)

    async def go():
        ((mid, fields),) = await w.q.read_new(w.consumer, 8, 10)
        await w.handle(mid, fields)
        # 확인 직전에 죽었다고 가정: 같은 작업을 스트림에 다시 넣는다
        await w.q._r.xadd(STREAM, fields)
        for mid2, f2 in await w.q.read_new(w.consumer, 8, 10):
            await w.handle(mid2, f2)
        return w.repo._conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0], w.collection

    count, _ = run(client, go)
    assert count == 1
    view = client.get("/api/collection", headers={"X-Collection-Key": KEY}).json()
    assert view["owned_count"] == 1 and view["granted_today"] == 1


def test_resume_after_save_does_not_insert_or_reward_twice(client, server, settings):
    """저장·보상 뒤 집계 전에 죽은 작업을 다시 처리해도 중복이 없다."""
    set_alive(client, server)
    h = {**sid(), "X-Collection-Key": KEY}
    client.post("/api/reports", json=body(), headers=h)
    w = make_worker(client, server, settings)
    calls = {"n": 0}

    async def go():
        orig = w.store.record_props

        async def flaky(*a, **k):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("redis hiccup")
            return await orig(*a, **k)

        w.store.record_props = flaky
        ((mid, fields),) = await w.q.read_new(w.consumer, 8, 10)
        await w.handle(mid, fields)  # 첫 시도 실패 → 같은 핸들 안에서 재시도
        n = w.repo._conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        return n

    assert run(client, go) == 1
    view = client.get("/api/collection", headers={"X-Collection-Key": KEY}).json()
    assert view["granted_today"] == 1


def test_gives_up_after_max_attempts_and_reports_failure(client, server, settings, monkeypatch):
    monkeypatch.setattr("app.worker.RETRY_PAUSE_SECONDS", 0)
    set_alive(client, server)
    h = sid()
    j = client.post("/api/reports", json=body(), headers=h).json()
    w = make_worker(client, server, settings)

    async def go():
        async def boom(*a, **k):
            raise RuntimeError("db down")

        w.repo.insert_report = boom
        for mid, fields in await w.q.read_new(w.consumer, 8, 10):
            await w.handle(mid, fields)
        return await w.q._r.xlen(STREAM)

    assert run(client, go) == 0
    assert client.get(f"/api/reports/jobs/{j['job_id']}", headers=h).json() == {"status": "failed"}


def test_xautoclaim_recovers_unacked_old_job(client, server, settings):
    set_alive(client, server)
    h = sid()
    j = client.post("/api/reports", json=body(), headers=h).json()
    w = make_worker(client, server, settings)

    async def go():
        # 죽은 소비자가 읽기만 하고 확인하지 못한 작업
        await w.q.read_new("worker-dead", 8, 10)
        assert await w.reclaim(10_000) == 0  # 아직 오래되지 않음
        await asyncio.sleep(0.05)
        assert await w.reclaim(10) == 1
        await asyncio.gather(*w._tasks)
        return await w.q.get_state(j["job_id"]), await w.q._r.xlen(STREAM)

    state, left = run(client, go)
    assert state["status"] == "done" and left == 0


def test_malformed_job_is_dropped(client, server, settings):
    w = make_worker(client, server, settings)

    async def go():
        await w.q._r.xadd(STREAM, {"job_id": "bad", "data": "not json"})
        for mid, fields in await w.q.read_new(w.consumer, 8, 10):
            await w.handle(mid, fields)
        return await w.q._r.xlen(STREAM)

    assert run(client, go) == 0


def test_run_loop_alive_key_and_graceful_stop(client, server, settings):
    set_alive(client, server, on=False)
    h = sid()
    w = make_worker(client, server, settings)

    async def go():
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        for _ in range(50):  # 생존 키가 생길 때까지
            if await w.q.worker_alive():
                break
            await asyncio.sleep(0.02)
        alive = await w.q.worker_alive()
        stop.set()
        await task
        return alive, await w.q.worker_alive()

    alive, after = run(client, go)
    assert alive is True and after is False  # 종료하면 생존 키를 지운다
    # 종료 뒤엔 웹이 직접 처리
    assert client.post("/api/reports", json=body(), headers=h).status_code == 201


def test_run_loop_processes_job_end_to_end(client, server, settings):
    set_alive(client, server)
    h = sid()
    j = client.post("/api/reports", json=body(), headers=h).json()
    w = make_worker(client, server, settings)

    async def go():
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        for _ in range(100):
            st = await w.q.get_state(j["job_id"])
            if st and st["status"] == "done":
                break
            await asyncio.sleep(0.02)
        stop.set()
        await task
        return st

    assert run(client, go)["status"] == "done"


# ---- 웹: 구독 → WS ----
def _ws_join(client, session_id: str, place: str = DEFAULT_PLACE_ID):
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    ws.send_json(
        {
            "type": "join",
            "session_id": session_id,
            "nickname": "민수",
            "place_id": place,
            "character": "m",
        }  # fmt: skip
    )
    assert ws.receive_json()["type"] == "welcome"
    return cm, ws


def _wait_subscribed(client, server):
    async def go():
        r = await _redis(server)
        for _ in range(100):
            if (await r.pubsub_numsub(EVENTS))[0][1] >= 1:
                return True
            await asyncio.sleep(0.02)
        return False

    assert run(client, go)


def _recv_until(ws, kind: str, limit: int = 20):
    for _ in range(limit):
        m = ws.receive_json()
        if m.get("type") == kind:
            return m
    raise AssertionError(f"{kind} 메시지를 못 받음")


def test_event_goes_to_reporter_ws_and_region_rooms(client, server, settings):
    _wait_subscribed(client, server)
    set_alive(client, server)
    me = str(uuid.uuid4())
    cm1, ws1 = _ws_join(client, me)
    cm2, ws2 = _ws_join(client, str(uuid.uuid4()))
    try:
        j = client.post("/api/reports", json=body(), headers={"X-Session-Id": me}).json()
        w = make_worker(client, server, settings)
        drain(client, w)
        got = _recv_until(ws1, "report_result")
        assert got["job_id"] == j["job_id"] and got["is_fallback"] is False
        assert got["result"]["weather_mood"] == "SUDDEN_RAIN" and isinstance(got["report_id"], int)
        assert "reward" in got
        added = _recv_until(ws1, "report_added")
        assert added["report"]["report_id"] == got["report_id"] and "board" in added
        # 다른 사람에게는 report_added 만(report_result 는 제보자에게만)
        seen = []
        for _ in range(20):
            m = ws2.receive_json()
            seen.append(m["type"])
            if m["type"] == "report_added":
                break
        assert "report_result" not in seen and seen[-1] == "report_added"
    finally:
        cm1.__exit__(None, None, None)
        cm2.__exit__(None, None, None)


def test_failed_event_reaches_reporter_ws(client, server):
    _wait_subscribed(client, server)
    me = str(uuid.uuid4())
    cm, ws = _ws_join(client, me)
    try:

        async def go():
            q = JobQueue(await _redis(server), Settings(_env_file=None))
            await q.publish({"job_id": "j" * 32, "status": "failed", "session_id": me})

        run(client, go)
        got = _recv_until(ws, "report_result")
        assert got["error"] == "failed"
    finally:
        cm.__exit__(None, None, None)


def test_duplicate_event_delivered_once(client, server):
    _wait_subscribed(client, server)
    me = str(uuid.uuid4())
    cm, ws = _ws_join(client, me)
    try:

        async def go():
            q = JobQueue(await _redis(server), Settings(_env_file=None))
            for _ in range(2):
                await q.publish({"job_id": "d" * 32, "status": "failed", "session_id": me})
            await q.publish({"job_id": "e" * 32, "status": "failed", "session_id": me})

        run(client, go)
        assert _recv_until(ws, "report_result")["job_id"] == "d" * 32
        assert _recv_until(ws, "report_result")["job_id"] == "e" * 32  # d 는 한 번만
    finally:
        cm.__exit__(None, None, None)


def test_listener_reconnects_after_error(server):
    """구독이 끊기면(예외) 다시 연결해 이어서 받는다."""
    from app.reportjobs import run_event_listener

    got: list[dict] = []

    class Flaky:
        def __init__(self, inner):
            self.inner = inner
            self.calls = 0

        def pubsub(self):
            self.calls += 1
            ps = self.inner.pubsub()
            if self.calls == 1:

                async def bad(*a, **k):
                    raise ConnectionError("dropped")

                ps.subscribe = bad
            return ps

    async def main():
        r = await _redis(server)
        flaky = Flaky(r)

        async def handler(ev):
            got.append(ev)

        task = asyncio.create_task(run_event_listener(flaky, handler, retry_seconds=0.01))
        for _ in range(100):
            if (await r.pubsub_numsub(EVENTS))[0][1] >= 1:
                break
            await asyncio.sleep(0.02)
        await r.publish(EVENTS, json.dumps({"job_id": "r" * 32}))
        for _ in range(100):
            if got:
                break
            await asyncio.sleep(0.02)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        return flaky.calls

    assert asyncio.run(main()) >= 2
    assert got and got[0]["job_id"] == "r" * 32


def test_job_state_ttl_10_minutes(client, server):
    set_alive(client, server)
    j = client.post("/api/reports", json=body(), headers=sid()).json()

    async def go():
        r = await _redis(server)
        return await r.ttl(job_key(j["job_id"]))

    assert 500 < run(client, go) <= 600


def test_worker_records_queue_wait_and_e2e_metrics(client, server, settings):
    def count(name):
        return metrics.REGISTRY.get_sample_value(name + "_count") or 0.0

    wait0, e2e0 = count("wc_report_queue_wait_seconds"), count("wc_report_e2e_seconds")
    set_alive(client, server)
    client.post("/api/reports", json=body(), headers=sid())
    drain(client, make_worker(client, server, settings))
    assert count("wc_report_queue_wait_seconds") == wait0 + 1
    assert count("wc_report_e2e_seconds") == e2e0 + 1

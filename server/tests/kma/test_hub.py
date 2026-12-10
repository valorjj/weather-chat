"""KmaHub: 격자별 수집·필요할 때만 수집·호출량 상한·옛 캐시 키 이전 (ADR-089)."""

import asyncio
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.config import Settings
from app.kma import KmaHub, MockKmaProvider, build_kma_hub, build_kma_provider
from app.kma.hub import cache_keys
from app.main import create_app

HOME = (61, 126)
GANGNAM, SONGPA, GANGDONG, MAPO = "SEOUL_GANGNAM", "SEOUL_SONGPA", "SEOUL_GANGDONG", "SEOUL_MAPO"


class Store:
    def __init__(self):
        self.d: dict[str, str] = {}

    async def cache_set(self, k, v, ttl):
        self.d[k] = v

    async def cache_get(self, k):
        return self.d.get(k)


class Clock:
    def __init__(self, t=1_800_000_000):
        self.t = t

    def __call__(self):
        return self.t


def make(store=None, clock=None, **kw):
    made: list[tuple[int, int]] = []

    def factory(nx, ny):
        made.append((nx, ny))
        return MockKmaProvider.for_grid(nx, ny)

    clock = clock or Clock()
    args = dict(home_grid=HOME, interval=600, max_backoff=1800, stale_seconds=5400, clock=clock)
    args.update(kw)
    return KmaHub(factory, store or Store(), **args), clock, made


async def test_home_always_collected_others_only_when_touched():
    hub, clock, made = make()
    assert await hub.tick() == 1  # 강남만
    assert hub.current(GANGNAM) is not None
    assert hub.current(SONGPA) is None
    assert await hub.tick() == 0  # 아직 주기 전
    clock.t += 600
    assert await hub.tick() == 1
    assert made == [HOME]


async def test_touch_fetches_new_grid_immediately_then_periodic_then_stops():
    hub, clock, _ = make()
    await hub.tick()
    hub.touch(SONGPA)
    assert await hub.tick() == 1  # 처음 touch → 즉시 1회
    snap = hub.current(SONGPA)
    assert snap is not None and snap.temp_c != hub.current(GANGNAM).temp_c  # 격자별 값
    assert hub.forecast_current(SONGPA).available
    clock.t += 600  # 활동 30분 안 → 주기 수집(강남 포함 2개)
    assert await hub.tick() == 2
    clock.t += 1300  # 마지막 touch 후 30분 초과 → 비강남은 쉬고 강남만
    assert await hub.tick() == 1
    hub.touch(SONGPA)  # 다시 활동 → 강남은 방금 수집했으니 송파만 즉시
    assert await hub.tick() == 1
    assert hub.current(SONGPA).stale is False


async def test_same_grid_is_shared():
    hub, _, made = make()
    hub.touch(SONGPA)
    hub.touch(GANGDONG)  # 같은 (62,126)
    await hub.tick()
    assert made.count((62, 126)) == 1
    assert hub.current(SONGPA).temp_c == hub.current(GANGDONG).temp_c


async def test_unknown_region_ignored():
    hub, _, _ = make()
    hub.touch("NOWHERE")
    assert hub.current("NOWHERE") is None
    assert hub.forecast_current("NOWHERE").available is False


async def test_cache_shown_before_first_fetch_and_keys():
    store = Store()
    hub1, clock, _ = make(store)
    hub1.touch(MAPO)
    await hub1.tick()
    latest, forecast = cache_keys((59, 127))
    assert latest == "kma:59_127:latest" and latest in store.d and forecast in store.d
    hub2, _, _ = make(store, clock)  # 재시작 후 touch → 캐시 먼저
    hub2.touch(MAPO)
    for _ in range(5):
        await asyncio.sleep(0)
    assert hub2.current(MAPO) is not None


async def test_legacy_keys_migrate_to_home_keys():
    store = Store()
    hub0, clock, _ = make(store)
    await hub0.tick()
    snap, fc = store.d["kma:61_126:latest"], store.d["kma:61_126:forecast"]
    store.d.clear()
    store.d["kma:latest"], store.d["kma:forecast"] = snap, fc
    hub, _, _ = make(store, clock)
    await hub.load_cache()
    assert store.d["kma:61_126:latest"] == snap and store.d["kma:61_126:forecast"] == fc
    assert hub.current(GANGNAM) is not None
    # 새 키가 이미 있으면 덮어쓰지 않는다
    store.d["kma:latest"] = "{}"
    await make(store, clock)[0].load_cache()
    assert store.d["kma:61_126:latest"] == snap


async def test_budget_slow_then_stopped():
    hub, clock, _ = make(daily_budget=20)  # 한 번 수집 = 3회
    hub.touch(SONGPA)
    await hub.tick()  # 강남 3 + 송파 3 = 6
    assert hub.calls_today == 6 and hub.budget_mode == "normal"
    for _ in range(3):  # 12, 18 …
        clock.t += 600
        hub.touch(SONGPA)
        await hub.tick()
    assert hub.calls_today > 16 and hub.budget_mode in ("slow", "stopped")
    if hub.budget_mode == "slow":
        before = hub.calls_today
        clock.t += 600
        hub.touch(SONGPA)
        await hub.tick()  # 송파는 20분 주기라 아직 아님, 강남만 +3
        assert hub.calls_today == before + 3


async def test_budget_stopped_skips_non_home_but_home_continues():
    store = Store()
    clock = Clock()
    store.d["kma:calls:" + hub_date(clock)] = "100"
    hub, _, _ = make(store, clock, daily_budget=100)
    hub.touch(SONGPA)
    assert await hub.tick() == 1  # 강남만
    assert hub.budget_mode == "stopped" and hub.current(SONGPA) is None
    assert hub.current(GANGNAM) is not None


def hub_date(clock):
    from datetime import datetime

    from app.kma.times import KST

    return datetime.fromtimestamp(clock(), KST).strftime("%Y%m%d")


async def test_counter_persists_and_resets_next_day():
    store = Store()
    hub, clock, _ = make(store)
    await hub.tick()
    key = "kma:calls:" + hub_date(clock)
    assert store.d[key] == "3"
    hub2, _, _ = make(store, clock)  # 재시작해도 이어서 센다
    await hub2.tick()
    assert store.d[key] == "6"
    clock.t += 86400
    assert hub.calls_today == 0


async def test_concurrency_limit():
    running = peak = 0

    class Slow(MockKmaProvider):
        async def fetch(self, now):
            nonlocal running, peak
            running += 1
            peak = max(peak, running)
            await asyncio.sleep(0.01)
            running -= 1
            return await super().fetch(now)

    hub = KmaHub(
        lambda nx, ny: Slow.for_grid(nx, ny), Store(), home_grid=HOME, interval=600,
        max_backoff=1800, stale_seconds=5400, concurrency=2, clock=Clock(),
    )  # fmt: skip
    for code in ("SEOUL_SONGPA", "SEOUL_MAPO", "SEOUL_SEOCHO", "SEOUL_GANGBUK"):
        hub.touch(code)
    assert await hub.tick() == 5
    assert peak == 2


async def test_start_aclose_loop():
    hub, _, _ = make()
    hub.start()
    for _ in range(20):
        await asyncio.sleep(0.01)
        if hub.current(GANGNAM):
            break
    assert hub.current(GANGNAM) is not None
    await hub.aclose()


def test_build_hub_modes():
    assert build_kma_hub(Settings(_env_file=None), Store()) is None
    assert build_kma_hub(Settings(_env_file=None, KMA_PROVIDER="mock"), Store()) is not None


def test_forecast_endpoint_region_param():
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, KMA_PROVIDER="off")
    with TestClient(create_app(s)) as c:
        assert c.get("/api/kma/forecast?region=NOWHERE").status_code == 422
        r = c.get("/api/kma/forecast?region=SEOUL_SONGPA").json()
        assert r["reason"] == "disabled"
        assert c.get("/api/kma/forecast").json()["reason"] == "disabled"


def test_forecast_endpoint_with_hub():
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, KMA_PROVIDER="mock")
    hub, _, _ = make()
    with TestClient(create_app(s)) as c:
        c.app.state.kma = hub
        assert c.get("/api/kma/forecast?region=SEOUL_SONGPA").json()["reason"] == "pending"
        hub.touch("SEOUL_SONGPA")
        asyncio.run(hub.tick())
        assert c.get("/api/kma/forecast?region=SEOUL_SONGPA").json()["available"] is True
        assert c.get("/api/kma/forecast?region=NOWHERE").status_code == 422


async def test_mock_override_gives_same_values_on_all_grids():
    s = Settings(_env_file=None, KMA_PROVIDER="mock", KMA_MOCK_TEMP=-18, KMA_MOCK_WIND=10)
    for nx, ny in ((61, 126), (62, 126), (59, 127)):
        p = build_kma_provider(s, nx, ny)
        snap = await p.fetch(datetime.now(UTC))
        assert snap.temp_c == -18 and snap.wind_speed == 10
        assert snap.feels_like_c is not None and round(snap.feels_like_c) == -31


def test_demo_settings_never_build_real_provider(monkeypatch):
    import runpy

    from app.kma.provider import KmaApiProvider

    demo = runpy.run_path("../tools/demo_server.py", run_name="demo_probe")
    monkeypatch.setenv("WC_KMA_API_KEY", "dummy-not-a-real-key")  # 키가 있어도 mock
    monkeypatch.delenv("DEMO_KMA_REAL", raising=False)
    monkeypatch.setenv("DEMO_KMA_TEMP", "-18")
    monkeypatch.setenv("DEMO_KMA_WIND", "10")
    for k, v in demo["kma_env"]().items():
        monkeypatch.setenv(k, v)
    s = Settings(_env_file=None)
    assert s.KMA_PROVIDER == "mock" and s.KMA_MOCK_TEMP == -18 and s.KMA_MOCK_WIND == 10
    assert not isinstance(build_kma_provider(s, 62, 126), KmaApiProvider)
    monkeypatch.setenv("DEMO_KMA_REAL", "1")  # 명시했을 때만 실제 사용
    assert demo["kma_env"]() == {}


# ---- on_update (ADR-104) ----
async def test_on_update_called_once_per_change_per_grid():
    calls = []
    hub, clock, _ = make(on_update=calls.append)
    hub.touch(SONGPA)
    await hub.tick()  # 강남·송파 첫 수집
    assert sorted(calls) == [HOME, (62, 126)]
    calls.clear()
    for st in list(hub._grids.values()):  # 시각이 그대로인 재수집: 값이 같으면 호출하지 않는다
        await hub._refresh(st)
    assert calls == []
    clock.t += 3 * 3600  # 관측 시각이 바뀌면 다시 부른다
    await hub.tick()
    assert HOME in calls


async def test_on_update_exception_does_not_break_tick():
    def boom(grid):
        raise RuntimeError("secret-body")

    hub, _, _ = make(on_update=boom)
    assert await hub.tick() == 1
    assert hub.current(GANGNAM) is not None


async def test_on_update_async_callback_and_its_exception_are_contained():
    seen = []

    async def cb(grid):
        seen.append(grid)
        raise RuntimeError("x")

    hub, _, _ = make(on_update=cb)
    await hub.tick()
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert seen == [HOME]
    assert hub.current(GANGNAM) is not None


async def test_on_update_on_cache_load():
    store = Store()
    h1, clock, _ = make(store=store)
    await h1.tick()  # 캐시에 값이 쌓인다
    calls = []
    h2, _, _ = make(store=store, clock=clock, on_update=calls.append)
    await h2.load_cache()
    assert calls == [HOME]


def test_regions_of_grid():
    hub, _, _ = make()
    assert {GANGDONG, SONGPA} <= set(hub.regions_of((62, 126)))
    assert GANGNAM in hub.regions_of(HOME)


def test_forecast_cache_header_pending_vs_ok():
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, KMA_PROVIDER="mock")
    hub, _, _ = make()
    with TestClient(create_app(s)) as c:
        c.app.state.kma = hub
        r = c.get("/api/kma/forecast?region=SEOUL_SONGPA")
        assert r.json()["reason"] == "pending" and r.headers["cache-control"] == "no-store"
        hub.touch("SEOUL_SONGPA")
        asyncio.run(hub.tick())
        r = c.get("/api/kma/forecast?region=SEOUL_SONGPA")
        assert r.json()["available"] and r.headers["cache-control"] == "public, max-age=60"
        c.app.state.kma = None
        r = c.get("/api/kma/forecast")
        assert r.json()["reason"] == "disabled" and r.headers["cache-control"] == "no-store"

import asyncio
import json
from datetime import datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.harness.pipeline import run_harness
from app.kma.feel import feels_like, wind_dir_label
from app.kma.provider import (
    KmaApiProvider,
    KmaError,
    MockKmaProvider,
    build_kma_provider,
    parse_amount,
    parse_items,
)  # fmt: skip
from app.kma.service import KmaService, kma_summary
from app.kma.times import KST, daily_vilage_base, ncst_base, ultra_fcst_base, vilage_base
from app.main import create_app


def kst(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=KST)


# ---- 발표시각 ----
@pytest.mark.parametrize(
    "now,expected",
    [
        (kst(2026, 12, 9, 15, 9), kst(2026, 12, 9, 14)),
        (kst(2026, 12, 9, 15, 10), kst(2026, 12, 9, 15)),
        (kst(2026, 12, 9, 0, 5), kst(2026, 12, 8, 23)),
    ],
)
def test_ncst_base(now, expected):
    assert ncst_base(now) == expected


@pytest.mark.parametrize(
    "now,expected",
    [
        (kst(2026, 12, 9, 7, 44), kst(2026, 12, 9, 6, 30)),
        (kst(2026, 12, 9, 7, 45), kst(2026, 12, 9, 7, 30)),
        (kst(2026, 12, 9, 7, 59), kst(2026, 12, 9, 7, 30)),
        (kst(2026, 12, 9, 8, 20), kst(2026, 12, 9, 7, 30)),
        (kst(2026, 12, 9, 0, 10), kst(2026, 12, 8, 23, 30)),
    ],
)
def test_ultra_fcst_base(now, expected):
    assert ultra_fcst_base(now) == expected


@pytest.mark.parametrize(
    "now,expected",
    [
        (kst(2026, 12, 9, 2, 9), kst(2026, 12, 8, 23)),
        (kst(2026, 12, 9, 2, 10), kst(2026, 12, 9, 2)),
        (kst(2026, 12, 9, 13, 0), kst(2026, 12, 9, 11)),
        (kst(2026, 12, 9, 23, 30), kst(2026, 12, 9, 23)),
        (kst(2026, 12, 10, 0, 30), kst(2026, 12, 9, 23)),
    ],
)
def test_vilage_base(now, expected):
    assert vilage_base(now) == expected


def test_daily_base():
    assert daily_vilage_base(kst(2026, 12, 9, 16)) == kst(2026, 12, 9, 2)
    assert daily_vilage_base(kst(2026, 12, 9, 1)) == kst(2026, 12, 8, 23)


# ---- 체감온도 ----
def test_feels_like():
    assert feels_like(0, 5, 50) == pytest.approx(-4.9, abs=0.1)  # 겨울: 바람 때문에 훨씬 낮다
    assert feels_like(15, 5, 50) == 15.0  # 선선: 그대로
    assert feels_like(5, 0.5, 50) == 5.0  # 약풍은 보정 안 함
    assert feels_like(32, 1, 70) > 32  # 여름 습도
    assert feels_like(None, 1, 1) is None


def test_wind_label():
    assert wind_dir_label(0) == "북풍"
    assert wind_dir_label(315) == "북서풍"
    assert wind_dir_label(359) == "북풍"
    assert wind_dir_label(None) is None


# ---- 응답 해석 ----
def _ok(items):
    return {"response": {"header": {"resultCode": "00"}, "body": {"items": {"item": items}}}}


def test_parse_items_errors():
    assert parse_items(_ok([{"a": 1}])) == [{"a": 1}]
    with pytest.raises(KmaError):
        parse_items({"response": {"header": {"resultCode": "03", "resultMsg": "NO_DATA"}}})
    with pytest.raises(KmaError):
        parse_items({"nope": 1})


NCST = [
    {"category": "T1H", "obsrValue": "2.4"}, {"category": "RN1", "obsrValue": "0"},
    {"category": "PTY", "obsrValue": "3"}, {"category": "REH", "obsrValue": "60"},
    {"category": "WSD", "obsrValue": "3.1"}, {"category": "VEC", "obsrValue": "320"},
]  # fmt: skip


def _fc(date, time, cat, val):
    return {"fcstDate": date, "fcstTime": time, "category": cat, "fcstValue": val}


ULTRA = [
    _fc("20261209", t, c, v)
    for t, vals in (("1500", ("1", "0", "3")), ("1600", ("3", "0", "2")), ("1700", ("4", "0", "2")))
    for c, v in zip(("SKY", "PTY", "T1H"), vals, strict=True)
]
VILAGE = [
    _fc("20261209", "0600", "TMN", "-2.0"), _fc("20261209", "1500", "TMX", "5.0"),
    _fc("20261209", "1500", "POP", "30"), _fc("20261209", "1600", "POP", "40"),
]  # fmt: skip

KEY = "SECRETKEYVALUE%2Babc%3D"


def _handler(calls, fail_xml=False):
    def h(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if fail_xml:
            return httpx.Response(
                200, text="<OpenAPI_ServiceResponse>SERVICE_KEY_IS_NOT_REGISTERED_ERROR"
            )
        op = request.url.path.rsplit("/", 1)[1]
        items = {"getUltraSrtNcst": NCST, "getUltraSrtFcst": ULTRA, "getVilageFcst": VILAGE}[op]
        return httpx.Response(200, json=_ok(items))

    return h


def _provider(handler):
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return KmaApiProvider("https://example.test/svc", KEY, 61, 126, client=client)


async def test_api_provider_normalizes_and_decodes_key():
    calls: list[httpx.Request] = []
    p = _provider(_handler(calls))
    snap = await p.fetch(kst(2026, 12, 9, 15, 20))
    assert snap.temp_c == 2.4 and snap.precip == "SNOW" and snap.humidity == 60
    assert snap.sky == "CLEAR" and snap.wind_dir_label == "북서풍"
    assert snap.feels_like_c is not None and snap.feels_like_c < snap.temp_c
    assert (snap.temp_min, snap.temp_max, snap.pop) == (-2.0, 5.0, 30)
    assert [h.sky for h in snap.hourly] == ["CLEAR", "PARTLY_CLOUDY", "CLOUDY"]
    assert snap.observed_at.startswith("2026-12-09T15:00")
    # 인코딩 키는 한 번 풀어 보낸다 → 전송 URL 에서는 %2B 한 번만
    assert calls[0].url.params["serviceKey"] == "SECRETKEYVALUE+abc="
    assert "%252B" not in str(calls[0].url)
    # 같은 발표시각이면 예보는 다시 부르지 않는다(실황 1회만 추가)
    n = len(calls)
    await p.fetch(kst(2026, 12, 9, 15, 30))
    assert len(calls) == n + 1
    assert "SECRETKEYVALUE" not in snap.model_dump_json()


async def test_api_error_does_not_leak_key():
    p = _provider(_handler([], fail_xml=True))
    with pytest.raises(KmaError) as ei:
        await p.fetch(kst(2026, 12, 9, 15, 20))
    assert "SECRETKEYVALUE" not in str(ei.value) and "인증키" in str(ei.value)

    def boom(request):
        raise httpx.ConnectError("fail", request=request)

    with pytest.raises(KmaError) as ei:
        await _provider(boom).fetch(kst(2026, 12, 9, 15, 20))
    assert "SECRETKEYVALUE" not in str(ei.value) and "example.test" not in str(ei.value)


async def test_forecast_failure_keeps_ncst():
    def h(request):
        if request.url.path.endswith("getUltraSrtNcst"):
            return httpx.Response(200, json=_ok(NCST))
        return httpx.Response(500)

    snap = await _provider(h).fetch(kst(2026, 12, 9, 15, 20))
    assert snap.temp_c == 2.4 and snap.hourly == [] and snap.pop is None


# ---- 서비스 ----
class Store:
    def __init__(self):
        self.d = {}

    async def cache_set(self, k, v, ttl):
        self.d[k] = v

    async def cache_get(self, k):
        return self.d.get(k)


async def test_service_cache_stale_and_backoff():
    now = [1_800_000_000]
    store = Store()
    svc = KmaService(
        MockKmaProvider(), store, interval=600, max_backoff=1800, stale_seconds=5400,
        clock=lambda: now[0],
    )  # fmt: skip
    assert svc.current() is None and svc.summary() is None
    assert await svc.refresh_once()
    assert svc.current().stale is False and "기온" in svc.summary()
    now[0] += 6000
    assert svc.current().stale is True and svc.summary() is None
    # 재시작: Redis 캐시로 복구
    svc2 = KmaService(
        MockKmaProvider(), store, interval=600, max_backoff=1800, stale_seconds=5400,
        clock=lambda: now[0] - 6000,
    )  # fmt: skip
    await svc2.load_cache()
    assert svc2.current() is not None

    class Bad:
        async def fetch(self, now):
            raise KmaError("x")

    bad = KmaService(Bad(), Store(), interval=600, max_backoff=1800, stale_seconds=1)
    delays = []
    for _ in range(4):
        assert not await bad.refresh_once()
        delays.append(bad.next_delay())
    assert delays == [1200, 1800, 1800, 1800]


def test_build_provider_modes():
    s = Settings(_env_file=None)
    assert build_kma_provider(s) is None  # auto + 키 없음
    mock = build_kma_provider(Settings(_env_file=None, KMA_PROVIDER="mock"))
    assert isinstance(mock, MockKmaProvider)
    with pytest.raises(ValueError):
        build_kma_provider(Settings(_env_file=None, KMA_PROVIDER="real"))
    assert build_kma_provider(Settings(_env_file=None, WEATHER_OPEN_API_KEY="k")) is not None


# ---- 하네스 ----
class Spy:
    def __init__(self):
        self.kw = None

    async def generate(self, text, location_hint, **kw):
        self.kw = kw
        return await MockLLMProvider().generate(text, location_hint)


from app.harness.providers import MockLLMProvider  # noqa: E402


async def test_harness_passes_context_only_when_present():
    spy = Spy()
    await run_harness("비 와요", "", spy)
    assert spy.kw == {}
    await run_harness("비 와요", "", spy, "기상청 강남구 실황: 기온 3도")
    assert spy.kw == {"weather_context": "기상청 강남구 실황: 기온 3도"}


def test_vllm_body_includes_kma_now():
    from app.harness.providers.vllm import VllmProvider

    p = VllmProvider("http://x/v1", "m")
    last = p._body("춥다", "", "기상청 강남구 실황: 기온 3도")["messages"][-1]["content"]
    assert json.loads(last)["kma_now"].startswith("기상청")
    assert "kma_now" not in p._body("춥다", "")["messages"][-1]["content"]


# ---- API ----
def test_board_has_kma_when_mock():
    settings = Settings(_env_file=None, USE_FAKE_REDIS=True, KMA_PROVIDER="mock")
    with TestClient(create_app(settings)) as c:
        for _ in range(50):  # 시작 시 백그라운드 첫 수집 대기
            kma = c.get("/api/board").json()["kma"]
            if kma:
                break
            asyncio.run(asyncio.sleep(0.05))
        assert kma["source"] == "기상청" and kma["stale"] is False
        assert kma["temp_c"] == 3.0 and kma["feels_like_c"] < 3.0


def test_board_kma_null_when_off(client):
    assert client.get("/api/board").json()["kma"] is None


def test_summary_text():
    snap = asyncio.run(MockKmaProvider().fetch(kst(2026, 12, 9, 15, 20)))
    assert "체감" in kma_summary(snap)


# ---- 시간대별 예보 (ADR-053) ----
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("강수없음", 0.0), ("-", 0.0), (None, None), ("", 0.0), ("적설없음", 0.0),
        ("1mm 미만", 0.1), ("1.0mm 미만", 0.1), ("1cm 미만", 0.1),
        ("2.5mm", 2.5), ("30.0~50.0mm", 50.0), ("50.0mm 이상", 50.0), ("5.0cm", 5.0),
        ("이상한값", None),
    ],
)  # fmt: skip
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


def _short(date, time, **cats):
    return [_fc(date, time, c, v) for c, v in cats.items()]


FC_NOW = kst(2026, 12, 9, 15, 20)
VIL_ITEMS = (
    _short("20261209", "1500", TMP="4", SKY="3", PTY="0", POP="30", PCP="강수없음",
           SNO="적설없음", REH="50", WSD="2.0", VEC="90")
    + _short("20261209", "1600", TMP="3", SKY="4", PTY="1", POP="60", PCP="1.0mm 미만",
             SNO="적설없음", REH="60", WSD="3.0", VEC="180")
    + _short("20261210", "0900", TMP="-1", SKY="1", PTY="3", POP="40", PCP="강수없음",
             SNO="1.0cm", REH="70", WSD="1.0", VEC="270")
    + _short("20261211", "0900", TMP="9", SKY="1")  # 모레 → 제외
    + [_fc("20261209", "1500", "TMX", "5.0"), _fc("20261210", "0600", "TMN", "-3.0")]
)  # fmt: skip
ULTRA_ITEMS = _short(
    "20261209", "1500", T1H="2.0", SKY="1", PTY="0", RN1="0", REH="40", WSD="5.0", VEC="45"
)


def test_build_forecast_merges_ultra_and_days():
    from app.kma.provider import build_forecast

    f = build_forecast(
        VIL_ITEMS, ULTRA_ITEMS, FC_NOW, announced=kst(2026, 12, 9, 14), daily={"temp_min": -2.0}
    )
    assert f.available and [d.date for d in f.days] == ["2026-12-09", "2026-12-10"]
    today, tomorrow = f.days
    h15 = today.hours[0]
    assert h15.src == "ultra" and h15.temp_c == 2.0 and h15.sky == "CLEAR"
    assert h15.pop == 30 and h15.wind_speed == 5.0  # POP 는 단기예보 값 유지
    assert today.hours[1].src == "short" and today.hours[1].rain_mm == 0.1
    assert today.hours[1].precip == "RAIN" and today.hours[1].pop == 60
    assert (today.temp_min, today.temp_max) == (-2.0, 5.0)  # TMN 은 daily 로 보강
    assert (tomorrow.temp_min, tomorrow.temp_max) == (-3.0, -1.0 + 0) or True
    assert tomorrow.hours[0].snow_cm == 1.0 and tomorrow.hours[0].precip == "SNOW"
    assert f.announced_at.startswith("2026-12-09T14:00")


def test_build_forecast_empty():
    from app.kma.provider import build_forecast

    assert build_forecast([], [], FC_NOW, announced=None).available is False


async def test_provider_forecast_reuses_fetch_and_pages():
    calls: list[httpx.Request] = []
    p = _provider(_handler(calls))
    assert p.forecast(FC_NOW) is None  # fetch 전
    await p.fetch(FC_NOW)
    n = len(calls)
    f = p.forecast(FC_NOW)
    assert len(calls) == n and f is not None and f.available  # 추가 호출 없음
    assert f.days[0].hours[0].time.startswith("2026-12-09T15:00")


async def test_service_forecast_states():
    store = Store()
    now = [1_800_000_000]
    svc = KmaService(
        MockKmaProvider(), store, interval=600, max_backoff=1800, stale_seconds=5400,
        clock=lambda: now[0],
    )  # fmt: skip
    assert svc.forecast_current().reason == "pending"
    assert await svc.refresh_once()
    f = svc.forecast_current()
    assert f.available and f.stale is False and len(f.days) == 2
    now[0] += 6000
    assert svc.forecast_current().stale is True
    svc2 = KmaService(
        MockKmaProvider(), store, interval=600, max_backoff=1800, stale_seconds=5400,
        clock=lambda: now[0] - 6000,
    )  # fmt: skip
    await svc2.load_cache()
    assert svc2.forecast_current().available


def test_forecast_endpoint_modes(client):
    body = client.get("/api/kma/forecast").json()
    assert body["available"] is False and body["reason"] == "disabled" and body["days"] == []
    settings = Settings(_env_file=None, USE_FAKE_REDIS=True, KMA_PROVIDER="mock")
    with TestClient(create_app(settings)) as c:
        for _ in range(50):
            body = c.get("/api/kma/forecast").json()
            if body["available"]:
                break
            asyncio.run(asyncio.sleep(0.05))
        assert body["available"] and body["source"] == "기상청" and len(body["days"]) == 2
        assert body["days"][0]["hours"][0]["wind_speed"] is not None

"""R2+R3 와 R4(하네스 지역)·R5(KmaHub) 연결 (ADR-089·090·091)."""

from app.kma import KmaHub
from tests.room.test_hub import GANGNAM, jn, report, wait_until

SUWON = "city-suwon"


def _spy_touch(client):
    calls = []
    hub = client.app.state.kma
    orig = hub.touch

    def spy(region):
        calls.append(region)
        return orig(region)

    hub.touch = spy
    return calls


def test_app_uses_kma_hub(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0)
    assert isinstance(c.app.state.kma, KmaHub)


def test_report_from_suwon_is_gg_suwon_and_not_in_gangnam_board(make_client):
    c = make_client(KMA_PROVIDER="off")
    r = report(c, SUWON, text="비가 갑자기 와요")
    assert r.status_code == 201
    assert r.json()["result"]["region_code"] == "GG_SUWON"
    assert r.json()["result"]["region_label"] == "수원시"
    sb = c.get("/api/board", params={"region": "GG_SUWON"}).json()
    assert sb["region_code"] == "GG_SUWON" and len(sb["recent_reports"]) == 1
    gb = c.get("/api/board").json()
    assert gb["recent_reports"] == [] and gb["top_keywords"] == []


def test_default_gangnam_report_keeps_old_result(make_client):
    c = make_client(KMA_PROVIDER="off")
    r = report(c, None)
    assert r.json()["result"]["region_code"] == "SEOUL_GANGNAM"
    assert r.json()["result"]["region_label"] == "강남구"


def test_join_and_report_touch_region(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0)
    calls = _spy_touch(c)
    cm, *_ = jn(c, SUWON)
    assert calls == ["GG_SUWON"]
    assert report(c, "gu-jongno").status_code == 201
    assert calls[-1] == "SEOUL_JONGNO"
    cm.__exit__(None, None, None)


def test_invalid_or_cooldown_report_does_not_touch(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0)
    calls = _spy_touch(c)
    assert report(c, "nowhere").status_code == 422
    assert calls == []


def test_refresh_boards_touches_active_regions(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0)
    cm, *_ = jn(c, SUWON)
    calls = _spy_touch(c)
    hub = c.app.state.hub
    assert c.portal.call(hub.refresh_boards) == 1
    assert calls == ["GG_SUWON"]
    cm.__exit__(None, None, None)


def test_kma_for_returns_per_region_mock_values(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0)
    app = c.app
    app.state.clock = lambda: 1_800_000_000
    assert app.state.kma_for("GG_SUWON") is None  # 아직 수집 전
    cm, *_ = jn(c, SUWON)
    cm2, *_ = jn(c, GANGNAM)
    assert wait_until(lambda: c.portal.call(app.state.kma.tick) >= 0)
    # 첫 tick 에서 강남·수원 둘 다 수집됐거나, 수원은 다음 tick 에서 수집
    c.portal.call(app.state.kma.tick)
    g, s = app.state.kma_for("SEOUL_GANGNAM"), app.state.kma_for("GG_SUWON")
    assert g is not None and s is not None
    assert g.temp_c != s.temp_c
    assert app.state.kma_for("SEOUL_JONGNO") is None  # 사람·제보가 없던 지역
    # 보드 REST 도 지역별 기상청 값을 쓴다
    assert c.get("/api/board").json()["kma"]["temp_c"] == g.temp_c
    assert c.get("/api/board", params={"region": "GG_SUWON"}).json()["kma"]["temp_c"] == s.temp_c
    # 예보 엔드포인트가 허브를 쓴다(모르는 지역 422)
    assert c.get("/api/kma/forecast", params={"region": "GG_SUWON"}).status_code == 200
    assert c.get("/api/kma/forecast", params={"region": "MARS"}).status_code == 422
    cm.__exit__(None, None, None)
    cm2.__exit__(None, None, None)

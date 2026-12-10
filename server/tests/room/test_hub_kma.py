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


# ---- 첫 수집 직후 현황판 즉시 갱신 (ADR-104) ----
def _next_board_update(ws):
    for _ in range(10):
        m = ws.receive_json()
        if m["type"] == "board_updated":
            return m
    raise AssertionError("board_updated 없음")


def test_first_collection_pushes_board_with_kma_without_waiting(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0, BOARD_REFRESH_SECONDS=0)
    c.app.state.clock = lambda: 1_800_000_000
    cm, ws, welcome, _ = jn(c, SUWON)
    assert welcome["board"].get("kma") is None  # 입장 때는 수집 전
    c.portal.call(c.app.state.kma.tick)  # 수집 → 주기 루프 없이 바로 알림
    assert _next_board_update(ws)["board"]["kma"] is not None
    cm.__exit__(None, None, None)


def test_collection_updates_other_region_sharing_the_grid(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0, BOARD_REFRESH_SECONDS=0)
    c.app.state.clock = lambda: 1_800_000_000
    cm1, ws1, *_ = jn(c, "gu-songpa")
    cm2, ws2, *_ = jn(c, "gu-gangdong")  # 같은 격자
    cm3, ws3, w3, _ = jn(c, "gu-mapo")  # 다른 격자(아직 수집 전)
    c.portal.call(c.app.state.kma.tick)
    assert _next_board_update(ws1)["board"]["kma"] is not None
    assert _next_board_update(ws2)["board"]["kma"] is not None
    for cm in (cm1, cm2, cm3):
        cm.__exit__(None, None, None)


def test_refresh_region_skips_empty_region(make_client):
    c = make_client(KMA_PROVIDER="mock", KMA_REFRESH_SECONDS=0, BOARD_REFRESH_SECONDS=0)
    hub = c.app.state.hub
    calls = []
    orig = hub._board_for

    async def counting(region):
        calls.append(region)
        return await orig(region)

    hub._board_for = counting
    assert c.portal.call(hub.refresh_region, "GG_SUWON") is False
    assert calls == []
    cm, *_ = jn(c, SUWON)
    calls.clear()
    assert c.portal.call(hub.refresh_region, "GG_SUWON") is True
    assert calls == ["GG_SUWON"]
    cm.__exit__(None, None, None)


def test_update_during_join_is_not_lost(make_client):
    """입장 처리(보드 계산) 중에 수집이 끝나도, 입장 직후 kma 가 든 보드가 한 번 더 나간다."""
    c = make_client(KMA_PROVIDER="off", BOARD_REFRESH_SECONDS=0)
    hub = c.app.state.hub
    orig = hub._board_for
    state = {"first": True}

    async def racing(region):
        board = dict(await orig(region))
        if state["first"]:
            state["first"] = False
            await hub.refresh_region(region)  # 방에 아직 사람이 없어 건너뛴다(기록만 남는다)
            return board  # kma 없는 옛 보드
        board["kma"] = {
            "observed_at": "2026-12-10T10:00:00+09:00",
            "temp_c": 3.0,
            "sky": "CLEAR",
            "precip": "NONE",
            "stale": False,
        }
        return board

    hub._board_for = racing
    cm, ws, welcome, _ = jn(c, SUWON)
    assert welcome["board"].get("kma") is None
    assert _next_board_update(ws)["board"]["kma"]["temp_c"] == 3.0
    cm.__exit__(None, None, None)

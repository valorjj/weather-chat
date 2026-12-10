"""다중 방(RoomHub)·지역별 집계 (docs/10-regions.md §1.3·§2, ADR-080~)."""

import sqlite3
import time

from app.regions import DEFAULT_PLACE_ID
from tests.room.conftest import new_sid

GANGNAM = "gu-gangnam"
YEOKSAM = "stn-yeoksam"  # 강남구 소속 역
JONGNO = "gu-jongno"  # 다른 지역


def jn(client, place, nick="민수", sid=None):
    sid = sid or new_sid()
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    msg = {"type": "join", "session_id": sid, "nickname": nick}
    if place is not None:
        msg["place_id"] = place
    ws.send_json(msg)
    return cm, ws, ws.receive_json(), sid


def report(client, place=None, nick="제보", text="비가 갑자기 와요"):
    body = {"nickname": nick, "location_hint": "", "text": text}
    if place is not None:
        body["place_id"] = place
    return client.post("/api/reports", json=body, headers={"X-Session-Id": new_sid()})


def wait_until(cond, timeout=2.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    return cond()


# ---- 입장 ----
def test_join_without_place_is_gangnam_and_welcome_has_place(client):
    cm, _, w, _ = jn(client, None)
    assert w["type"] == "welcome"
    assert w["place"] == {
        "id": DEFAULT_PLACE_ID, "label": "강남구", "kind": "gu", "region": "SEOUL_GANGNAM",
        "template": "station_cross", "variant": 0,
    }  # fmt: skip
    cm.__exit__(None, None, None)


def test_join_unknown_place_is_error_and_retryable(client):
    with client.websocket_connect("/ws/room") as ws:
        ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "a", "place_id": "x"})
        assert ws.receive_json()["code"] == "invalid_place"
        ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "a", "place_id": 5})
        assert ws.receive_json()["code"] == "invalid_place"
        ws.send_json(
            {"type": "join", "session_id": new_sid(), "nickname": "a", "place_id": GANGNAM}
        )
        assert ws.receive_json()["type"] == "welcome"


def test_two_rooms_are_isolated(client):
    cm1, a, w1, _ = jn(client, GANGNAM, "에이")
    cm2, b, w2, _ = jn(client, JONGNO, "비")
    assert w2["place"]["id"] == JONGNO
    assert len(w2["players"]) == 1 and w2["player_count"] == 1  # 다른 방 사람이 안 보임
    a.send_json({"type": "chat", "text": "강남 채팅"})
    assert a.receive_json()["text"] == "강남 채팅"
    b.send_json({"type": "chat", "text": "종로 채팅"})
    m = b.receive_json()  # 강남 채팅이 섞였다면 이 메시지가 아니다
    assert m["type"] == "chat" and m["text"] == "종로 채팅"
    hub = client.app.state.hub
    assert hub.rooms[GANGNAM].player_count == 1 and hub.rooms[JONGNO].player_count == 1
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_capacity_is_per_room(make_client):
    c = make_client()  # 정원 2, 관람 1
    conns = [jn(c, GANGNAM, f"g{i}") for i in range(2)] + [jn(c, JONGNO, "j")]
    assert all(x[2]["you"]["role"] == "player" for x in conns)
    for cm, *_ in conns:
        cm.__exit__(None, None, None)


def test_same_session_moving_rooms_leaves_previous(client):
    cm0, w0, _, _ = jn(client, GANGNAM, "남음")
    sid = new_sid()
    cm1, old, _, _ = jn(client, GANGNAM, "이동", sid=sid)
    assert w0.receive_json()["type"] == "player_joined"
    w0.receive_json()  # capacity
    cm2, new, w, _ = jn(client, JONGNO, "이동", sid=sid)
    assert w["place"]["id"] == JONGNO
    seen = [old.receive_json()["code"]]
    assert seen == ["replaced"]
    left = w0.receive_json()
    assert left == {"type": "player_left", "session_id": sid}
    hub = client.app.state.hub
    assert not hub.rooms[GANGNAM].has_member(sid) and hub.rooms[JONGNO].has_member(sid)
    cm0.__exit__(None, None, None)
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


# ---- 접속 상한 ----
def test_total_connection_cap(make_client):
    c = make_client(TOTAL_CONNECTION_CAP=2, ROOM_CAPACITY=5)
    cm1, *_ = jn(c, GANGNAM)
    cm2, *_ = jn(c, JONGNO)
    cm3 = c.websocket_connect("/ws/room")
    ws = cm3.__enter__()
    ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "셋"})
    assert ws.receive_json()["code"] == "server_busy"
    cm3.__exit__(None, None, None)
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_reconnect_of_connected_session_not_blocked_by_cap(make_client):
    c = make_client(TOTAL_CONNECTION_CAP=1)
    sid = new_sid()
    cm1, *_ = jn(c, GANGNAM, sid=sid)
    cm2, _, w, _ = jn(c, GANGNAM, sid=sid)
    assert w["type"] == "welcome"
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


# ---- 빈 방 정리 ----
def test_empty_room_reaped_after_10_minutes_but_default_kept(client):
    hub = client.app.state.hub
    t = [1000.0]
    hub._now = lambda: t[0]
    cm, _, _, _ = jn(client, JONGNO)
    cm.__exit__(None, None, None)
    assert wait_until(lambda: hub.rooms[JONGNO].member_count == 0)
    assert wait_until(lambda: JONGNO in hub._empty_since)
    t[0] += 599
    assert hub.reap() == [] and JONGNO in hub.rooms
    t[0] += 2
    assert hub.reap() == [JONGNO] and JONGNO not in hub.rooms
    assert DEFAULT_PLACE_ID in hub.rooms  # 강남 광장은 유지
    assert hub.reap() == []


def test_reentering_cancels_reap(client):
    hub = client.app.state.hub
    t = [0.0]
    hub._now = lambda: t[0]
    cm, *_ = jn(client, JONGNO)
    cm.__exit__(None, None, None)
    assert wait_until(lambda: JONGNO in hub._empty_since)
    t[0] += 500
    cm2, *_ = jn(client, JONGNO)
    t[0] += 500
    assert hub.reap() == [] and JONGNO in hub.rooms
    cm2.__exit__(None, None, None)


# ---- 제보·집계 ----
def test_report_added_reaches_all_rooms_of_region_only(client):
    cm1, g, *_ = jn(client, GANGNAM)
    cm2, y, *_ = jn(client, YEOKSAM)
    cm3, j, *_ = jn(client, JONGNO)
    r = report(client, YEOKSAM)  # 역삼역에서 제보 → 강남구 집계
    assert r.status_code == 201
    for ws in (g, y):
        m = ws.receive_json()
        assert m["type"] == "report_added"
        assert m["board"]["region_code"] == "SEOUL_GANGNAM"
    j.send_json({"type": "chat", "text": "종로"})
    assert j.receive_json()["type"] == "chat"  # 종로 방에는 report_added 가 안 왔다
    for cm in (cm1, cm2, cm3):
        cm.__exit__(None, None, None)


def test_regions_are_aggregated_separately(client):
    assert report(client, JONGNO).status_code == 201
    assert report(client, JONGNO, nick="둘").status_code == 201
    jb = client.get("/api/board", params={"region": "SEOUL_JONGNO"}).json()
    assert jb["region_code"] == "SEOUL_JONGNO"
    assert jb["prop_reporter_counts"] == {"UMBRELLA": 2} and jb["active_props"] == ["UMBRELLA"]
    assert len(jb["recent_reports"]) == 2
    gb = client.get("/api/board").json()  # 지역 없음 = 강남
    assert gb["region_code"] == "SEOUL_GANGNAM"
    assert gb["top_keywords"] == [] and gb["recent_reports"] == [] and gb["active_props"] == []
    assert report(client, None).status_code == 201  # 장소 없음 = 강남
    assert len(client.get("/api/board").json()["recent_reports"]) == 1
    assert len(client.get("/api/board?region=SEOUL_JONGNO").json()["recent_reports"]) == 2


def test_report_invalid_place_is_422_and_keeps_cooldown(client):
    sid = {"X-Session-Id": new_sid()}
    body = {"nickname": "a", "location_hint": "", "text": "비와요", "place_id": "nowhere"}
    r = client.post("/api/reports", json=body, headers=sid)
    assert r.status_code == 422 and r.json()["detail"] == "invalid_place"
    ok = client.post("/api/reports", json={**body, "place_id": GANGNAM}, headers=sid)
    assert ok.status_code == 201  # 422 는 쿨다운을 쓰지 않았다


def test_board_unknown_region_422(client):
    r = client.get("/api/board", params={"region": "MARS"})
    assert r.status_code == 422 and r.json()["detail"] == "invalid_region"


def test_cooldown_is_global_across_regions(client):
    sid = {"X-Session-Id": new_sid()}
    body = {"nickname": "a", "location_hint": "", "text": "비와요"}
    assert client.post("/api/reports", json=body, headers=sid).status_code == 201
    r = client.post("/api/reports", json={**body, "place_id": JONGNO}, headers=sid)
    assert r.status_code == 429


def test_report_row_has_region_and_place(client, tmp_path):
    assert report(client, YEOKSAM).status_code == 201
    assert report(client, JONGNO).status_code == 201
    conn = sqlite3.connect(tmp_path / "t.db")
    rows = conn.execute("SELECT region_code, place_id FROM reports ORDER BY id").fetchall()
    assert rows == [("SEOUL_GANGNAM", YEOKSAM), ("SEOUL_JONGNO", JONGNO)]


# ---- 현황판 주기 갱신 ----
def test_refresh_boards_only_regions_with_people_and_once_per_region(client):
    app = client.app
    hub = app.state.hub
    calls = []
    orig = hub._board_for

    async def counting(region):
        calls.append(region)
        return await orig(region)

    hub._board_for = counting
    cm1, g, *_ = jn(client, GANGNAM)
    cm2, y, *_ = jn(client, YEOKSAM)
    jn_cm, j, *_ = jn(client, JONGNO)
    calls.clear()
    assert client.portal.call(hub.refresh_boards) == 2  # 강남·종로 2지역
    assert sorted(calls) == ["SEOUL_GANGNAM", "SEOUL_JONGNO"]  # 강남은 두 방이지만 1회
    for cm in (cm1, cm2, jn_cm):
        cm.__exit__(None, None, None)
    assert wait_until(lambda: hub.total_members() == 0)
    calls.clear()
    assert client.portal.call(hub.refresh_boards) == 0 and calls == []


def test_board_player_count_sums_region_rooms(client):
    cm1, *_ = jn(client, GANGNAM)
    cm2, *_ = jn(client, YEOKSAM)
    cm3, *_ = jn(client, JONGNO)
    assert client.get("/api/board").json()["player_count"] == 2
    assert client.get("/api/board?region=SEOUL_JONGNO").json()["player_count"] == 1
    assert client.get("/api/board").json()["capacity"] == 2
    for cm in (cm1, cm2, cm3):
        cm.__exit__(None, None, None)


# ---- 장소 요약 ----
def test_places_summary(make_client):
    c = make_client(PLACES_SUMMARY_CACHE_SECONDS=30)
    c.app.state.clock = lambda: 1_800_000_000
    conns = [jn(c, p)[0] for p in (GANGNAM, YEOKSAM, JONGNO)]
    cm4, *_ = jn(c, GANGNAM)
    closed = []
    try:
        _check_summary(c, lambda: (cm4.__exit__(None, None, None), closed.append(1)))
    finally:
        for cm in conns + ([] if closed else [cm4]):
            cm.__exit__(None, None, None)


def _check_summary(c, close4):
    assert report(c, JONGNO).status_code == 201
    s = c.get("/api/places/summary").json()
    assert s["places"] == [
        {"id": GANGNAM, "player_count": 2},
        {"id": JONGNO, "player_count": 1},
        {"id": YEOKSAM, "player_count": 1},
    ]
    regs = {r["code"]: r for r in s["regions"]}
    assert regs["SEOUL_JONGNO"]["dominant_mood"] == "SUDDEN_RAIN"
    assert regs["SEOUL_GANGNAM"]["player_count"] == 3
    assert "kma" not in s and "kma" not in regs["SEOUL_GANGNAM"]
    close4()  # 30초 캐시: 인원이 바뀌어도 같은 값
    assert wait_until(lambda: c.app.state.hub.rooms[GANGNAM].player_count == 1)
    assert c.get("/api/places/summary").json() == s
    c.app.state.clock = lambda: 1_800_000_031
    s2 = c.get("/api/places/summary").json()
    assert s2["places"][0] != {"id": GANGNAM, "player_count": 2}

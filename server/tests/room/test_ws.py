import uuid

import pytest
from starlette.websockets import WebSocketDisconnect

from tests.room.conftest import join, new_sid


def tag(client, sid):
    return client.app.state.tagger.tag(sid)


def test_welcome_and_join_leave_broadcast(client):
    cm1, a, w1, sid1 = join(client, "a")
    assert w1["type"] == "welcome"
    assert w1["you"] == {
        "session_id": sid1,
        "nickname": f"a#{tag(client, sid1)}",
        "role": "player",
        "character": "m",
    }
    assert w1["capacity"] == 2 and w1["player_count"] == 1
    assert [p["session_id"] for p in w1["players"]] == [sid1]
    assert set(w1["players"][0]) == {
        "session_id", "nickname", "x", "y", "dir", "character", "color", "sitting",
        "outfit", "trinket",
    }  # fmt: skip
    assert w1["board"]["region_code"] == "SEOUL_GANGNAM"
    assert (w1["players"][0]["x"], w1["players"][0]["y"]) in [(0, 0), (4, 4)]

    cm2, b, w2, sid2 = join(client, "b")
    assert w2["you"]["role"] == "player" and w2["player_count"] == 2
    assert {p["session_id"] for p in w2["players"]} == {sid1, sid2}
    assert (w2["players"][0]["x"], w2["players"][0]["y"]) != (
        w2["players"][1]["x"],
        w2["players"][1]["y"],
    )  # 비어 있는 스폰 우선
    assert a.receive_json()["type"] == "player_joined"
    cap = a.receive_json()
    assert cap == {"type": "capacity", "player_count": 2, "capacity": 2, "seat_available": False}

    cm2.__exit__(None, None, None)
    assert a.receive_json() == {"type": "player_left", "session_id": sid2}
    assert a.receive_json()["seat_available"] is True
    cm1.__exit__(None, None, None)


def test_spawn_fallback_when_all_taken(make_client):
    c = make_client(ROOM_CAPACITY=3)
    cms = [join(c, f"p{i}") for i in range(3)]
    last = cms[2][2]["players"][-1]
    assert c.app.state.room.tilemap.is_walkable(last["x"], last["y"])
    for cm, *_ in cms:
        cm.__exit__(None, None, None)


def test_spectator_flow_and_promote(client):
    cm1, a, _, sid1 = join(client, "a")
    cm2, b, _, _ = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    cm3, s, ws3, sid3 = join(client, "관람")
    assert ws3["you"]["role"] == "spectator"
    assert len(ws3["players"]) == 2
    assert ws3["player_count"] == 2

    s.send_json({"type": "move", "x": 1, "y": 0})
    assert s.receive_json()["type"] == "error"
    s.send_json({"type": "chat", "text": "hi"})
    assert s.receive_json() == {"type": "chat_rejected", "reason": "spectator"}
    s.send_json({"type": "promote"})
    assert s.receive_json() == {"type": "promote_rejected", "reason": "full"}
    a.send_json({"type": "promote"})
    assert a.receive_json() == {"type": "promote_rejected", "reason": "not_spectator"}

    # a 퇴장 → 관람자도 capacity(seat_available) 수신
    cm1.__exit__(None, None, None)
    assert s.receive_json() == {"type": "player_left", "session_id": sid1}
    cap = s.receive_json()
    assert cap["type"] == "capacity" and cap["seat_available"] is True

    s.send_json({"type": "promote"})
    promoted = s.receive_json()
    assert promoted["type"] == "promoted"
    assert promoted["you"]["role"] == "player"
    assert promoted["player"]["session_id"] == sid3
    assert s.receive_json()["type"] == "capacity"
    # 다른 연결에는 player_joined
    types = []
    while True:
        m = b.receive_json()
        types.append(m["type"])
        if m["type"] == "capacity" and m["seat_available"] is False:
            break
    assert "player_joined" in types
    # 승격 후 이동 가능
    s.send_json({"type": "move", "x": 0, "y": 0})
    assert s.receive_json()["type"] in ("player_moved", "move_rejected")
    cm2.__exit__(None, None, None)
    cm3.__exit__(None, None, None)


def test_room_full_closes(make_client):
    c = make_client(ROOM_CAPACITY=1, SPECTATOR_CAPACITY=1)
    cm1, *_ = join(c, "a")
    cm2, *_ = join(c, "b")
    with c.websocket_connect("/ws/room") as ws:
        ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "c"})
        err = ws.receive_json()
        assert err["type"] == "error" and err["code"] == "room_full"
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def _my_pos(w):
    p = [p for p in w["players"] if p["session_id"] == w["you"]["session_id"]][0]
    return p["x"], p["y"]


def test_move_validation_and_rate(client, clock):
    cm, ws, w, sid = join(client, "a")
    x, y = _my_pos(w)
    # 스폰 (0,0) 또는 (4,4). 반대 방향(맵 밖)·2칸·대각선은 거부
    outside = {"x": -1, "y": 0} if (x, y) == (0, 0) else {"x": 5, "y": 4}
    for target in (outside, {"x": x + 2 if x == 0 else x - 2, "y": y},
                   {"x": 1 if x == 0 else 3, "y": 1 if y == 0 else 3}):  # fmt: skip
        ws.send_json({"type": "move", **target})
        rej = ws.receive_json()
        assert rej["type"] == "move_rejected" and (rej["x"], rej["y"], rej["dir"]) == (x, y, "down")
        clock.advance(200)

    # 벽 (1,1): (1,0) 로 이동 후 아래로 → 거부 (스폰 (0,0) 기준)
    if (x, y) == (0, 0):
        ws.send_json({"type": "move", "x": 1, "y": 0})
        m = ws.receive_json()
        assert m == {"type": "player_moved", "session_id": sid, "x": 1, "y": 0, "dir": "right"}
        clock.advance(200)
        ws.send_json({"type": "move", "x": 1, "y": 1})
        r = ws.receive_json()
        assert (r["type"], r["x"], r["y"], r["dir"]) == ("move_rejected", 1, 0, "right")
        clock.advance(200)
        ws.send_json({"type": "move", "x": 2, "y": 0})
        assert ws.receive_json()["dir"] == "right"
        ws.send_json({"type": "move", "x": 3, "y": 0})
        assert ws.receive_json()["type"] == "player_moved"
    else:
        ws.send_json({"type": "move", "x": 3, "y": 4})
        assert ws.receive_json() == {
            "type": "player_moved", "session_id": sid, "x": 3, "y": 4, "dir": "left",
        }  # fmt: skip
        ws.send_json({"type": "move", "x": 2, "y": 4})
        assert ws.receive_json()["type"] == "player_moved"
    cm.__exit__(None, None, None)


def test_move_wall_and_broadcast_to_all(make_client, clock):
    """고정 시드로 스폰 위치와 무관하게 동작하도록 서버 상태를 직접 지정해 벽 충돌을 검증."""
    c = make_client()
    cm1, a, w1, sid1 = join(c, "a")
    cm2, b, w2, sid2 = join(c, "b")
    room = c.app.state.room
    me = room._members[sid1]
    me.x, me.y = 1, 0  # 벽 (1,1) 바로 위
    a.receive_json()  # (b 입장 알림은 a 에 이미 도착했으므로 아래에서 소비)
    a.receive_json()
    a.send_json({"type": "move", "x": 1, "y": 1})
    assert a.receive_json()["type"] == "move_rejected"
    clock.advance(200)
    a.send_json({"type": "move", "x": 2, "y": 0})
    ma, mb = a.receive_json(), b.receive_json()
    # b 는 a 의 입장 이후 메시지를 이미 소비하지 않았을 수 있어 player_moved 가 나올 때까지 읽는다
    while mb["type"] != "player_moved":
        mb = b.receive_json()
    assert ma == mb and ma["dir"] == "right" and ma["session_id"] == sid1
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_chat_rules(client, clock):
    cm1, a, *_ = join(client, "a")
    cm2, b, *_ = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    a.send_json({"type": "chat", "text": "  안녕하세요  "})
    ca = a.receive_json()
    assert ca["type"] == "chat" and ca["text"] == "안녕하세요" and ca["nickname"].startswith("a#")
    assert b.receive_json() == ca
    a.send_json({"type": "chat", "text": "또"})
    assert a.receive_json() == {"type": "chat_rejected", "reason": "rate_limited"}
    clock.advance(1000)
    a.send_json({"type": "chat", "text": "   "})
    assert a.receive_json() == {"type": "chat_rejected", "reason": "invalid"}
    a.send_json({"type": "chat", "text": "가" * 41})
    assert a.receive_json() == {"type": "chat_rejected", "reason": "invalid"}
    a.send_json({"type": "chat", "text": "카톡 주세요"})
    assert a.receive_json() == {"type": "chat_rejected", "reason": "banned"}
    a.send_json({"type": "chat", "text": "바람이 쎄요"})  # 금칙어 거부는 간격을 소모하지 않음
    assert a.receive_json()["type"] == "chat"
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_replaced_connection_keeps_seat(client):
    cm1, a1, w1, sid = join(client, "a")
    pos = _my_pos(w1)
    cm2, a2, w2, _ = join(client, "a-new", sid=sid)
    err = a1.receive_json()
    assert err["type"] == "error" and err["code"] == "replaced"
    assert w2["you"]["role"] == "player" and _my_pos(w2) == pos
    assert w2["player_count"] == 1 and len(w2["players"]) == 1
    # 이전 연결 정리가 새 연결의 자리를 지우지 않는다
    cm1.__exit__(None, None, None)
    assert client.app.state.room.player_count == 1
    a2.send_json({"type": "chat", "text": "ok"})
    assert a2.receive_json()["type"] == "chat"
    cm2.__exit__(None, None, None)


def test_join_required_invalid_message_and_join_errors(client):
    with client.websocket_connect("/ws/room") as ws:
        ws.send_json({"type": "move", "x": 1, "y": 1})
        assert ws.receive_json()["code"] == "join_required"
        ws.send_text("not json")
        assert ws.receive_json()["code"] == "invalid_message"
        ws.send_json({"type": "join", "session_id": "nope", "nickname": "a"})
        assert ws.receive_json()["code"] == "invalid_session"
        for nick in ("", "   ", "가" * 11, "카톡주세요", 5):
            ws.send_json({"type": "join", "session_id": new_sid(), "nickname": nick})
            assert ws.receive_json()["code"] == "invalid_nickname"
        ws.send_json({"type": "join", "session_id": str(uuid.uuid4()), "nickname": " ok "})
        w = ws.receive_json()
        assert w["type"] == "welcome" and w["you"]["nickname"].startswith("ok#")
        # 입장 후 잘못된 메시지: 연결 유지
        ws.send_text("{bad")
        assert ws.receive_json()["code"] == "invalid_message"
        ws.send_json({"type": "dance"})
        assert ws.receive_json()["code"] == "invalid_message"
        ws.send_json({"type": "move", "x": "1", "y": 0})
        assert ws.receive_json()["code"] == "invalid_message"
        ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "x"})
        assert ws.receive_json()["code"] == "invalid_message"
        ws.send_json({"type": "chat", "text": "아직 살아있음"})
        assert ws.receive_json()["type"] == "chat"


def test_report_added_reaches_ws(client):
    cm, ws, *_ = join(client, "a")
    rsid = new_sid()
    r = client.post(
        "/api/reports",
        json={"nickname": "제보", "location_hint": "", "text": "비가 갑자기 와요"},
        headers={"X-Session-Id": rsid},
    )
    assert r.status_code == 201
    msg = ws.receive_json()
    assert msg["type"] == "report_added"
    assert msg["report"]["report_id"] == r.json()["report_id"]
    assert msg["report"]["weather_mood"] == "SUDDEN_RAIN"
    assert msg["board"]["recent_reports"][0]["nickname"] == f"제보#{tag(client, rsid)}"
    cm.__exit__(None, None, None)


def test_board_refresh_broadcasts_only_on_change(client):
    app = client.app
    room = app.state.room
    cm, ws, *_ = join(client, "a")
    t = [1_800_000_000]
    app.state.clock = lambda: t[0]

    def report(sid):
        return client.post(
            "/api/reports",
            json={"nickname": "n", "location_hint": "", "text": "비가 갑자기 와요"},
            headers={"X-Session-Id": sid},
        )

    assert client.portal.call(room.refresh_board) is False  # 기준값 저장
    assert client.portal.call(room.refresh_board) is False  # 변화 없음
    report(new_sid()), report(new_sid())
    assert ws.receive_json()["type"] == "report_added"
    assert ws.receive_json()["board"]["active_props"] == ["UMBRELLA"]
    # report_added 로 이미 반영된 상태 → 변화 없음
    assert client.portal.call(room.refresh_board) is False
    # 61분 경과 → 윈도우에서 빠져 active_props 가 바뀐다 → board_updated
    t[0] += 61 * 60
    assert client.portal.call(room.refresh_board) is True
    msg = ws.receive_json()
    assert msg["type"] == "board_updated" and msg["board"]["active_props"] == []
    assert msg["board"]["dominant_mood"] == "UNCLEAR"
    cm.__exit__(None, None, None)


def test_refresh_loop_runs_and_cancels(make_client):
    c = make_client(BOARD_REFRESH_SECONDS=1)
    assert c.get("/api/health").status_code == 200
    # 종료(__exit__) 시 주기 작업이 취소되며 예외 없이 끝난다 (fixture teardown 에서 검증)


def test_dead_connection_is_cleaned(client):
    cm1, a, w1, sid1 = join(client, "a")
    cm2, b, *_ = join(client, "b")
    room = client.app.state.room

    class Dead:
        async def send_json(self, data):
            raise RuntimeError("closed")

        async def close(self, code=1000):
            pass

    from app.room.manager import Member

    room._members["dead"] = Member("dead", "d", "player", Dead(), 0, 0)
    msg = {"type": "chat", "session_id": "x", "nickname": "x", "text": "t"}
    client.portal.call(room.broadcast, msg)
    assert "dead" not in room._members
    seen = []
    for _ in range(8):
        seen.append(a.receive_json())
        if seen[-1]["type"] == "player_left":
            break
    assert {"type": "player_left", "session_id": "dead"} in seen
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def _place(c, sid, x, y):
    m = c.app.state.room._members[sid]
    m.x, m.y = x, y
    return m


def test_move_burst_allowed_but_sustained_speed_rejected(make_client, clock):
    """지연으로 이동이 뭉쳐 와도 burst(500ms) 안이면 통과, 평균 속도를 넘으면 거부 (ADR-135)."""
    c = make_client()
    cm, ws, w, sid = join(c, "a")
    m = _place(c, sid, 0, 0)
    # 같은 시각에 도착한 연속 이동 5칸(0..4 -> 100ms 간격 기준 400ms 몰림)은 모두 통과
    for x in range(1, 5):
        ws.send_json({"type": "move", "x": x, "y": 0})
        assert ws.receive_json()["type"] == "player_moved"
    assert m.x == 4
    # 시간이 흐르지 않은 채 계속 밀어 넣으면 결국 거부(속도 위반)
    kinds = []
    for _ in range(4):
        ws.send_json({"type": "move", "x": m.x + 1 if m.x < 4 else m.x - 1, "y": 0})
        kinds.append(ws.receive_json()["type"])
        if kinds[-1] == "player_moved":
            continue
        break
    assert "move_rejected" in kinds
    cm.__exit__(None, None, None)


def test_stale_epoch_move_dropped_after_rejection(make_client, clock):
    """거부 뒤 옛 epoch 로 온 이동은 조용히 버려 위치가 어긋나지 않는다. 새 epoch 이동은 통과."""
    c = make_client()
    cm, ws, w, sid = join(c, "a")
    m = _place(c, sid, 1, 0)  # (1,1) 은 벽
    ws.send_json({"type": "move", "x": 1, "y": 1, "epoch": 0})  # 벽 -> 거부, epoch 1
    rej = ws.receive_json()
    assert rej["type"] == "move_rejected" and rej["epoch"] == 1 and (rej["x"], rej["y"]) == (1, 0)
    clock.advance(200)
    # 거부 응답이 도착하기 전에 보낸 이동들(epoch 0): 인접한 칸이어도 적용·응답 모두 없음
    ws.send_json({"type": "move", "x": 2, "y": 0, "epoch": 0})
    ws.send_json({"type": "move", "x": 0, "y": 0, "epoch": 0})
    clock.advance(200)
    ws.send_json({"type": "move", "x": 2, "y": 0, "epoch": 1})
    nxt = ws.receive_json()  # 앞의 두 메시지에 대한 응답이 없어야 첫 응답이 이것이다
    assert nxt["type"] == "player_moved" and (nxt["x"], nxt["y"]) == (2, 0)
    assert (m.x, m.y) == (2, 0)
    cm.__exit__(None, None, None)


def test_move_without_epoch_is_legacy_compatible(make_client, clock):
    c = make_client()
    cm, ws, w, sid = join(c, "a")
    _place(c, sid, 1, 0)
    ws.send_json({"type": "move", "x": 1, "y": 1})
    assert ws.receive_json()["type"] == "move_rejected"
    clock.advance(200)
    ws.send_json({"type": "move", "x": 2, "y": 0})  # epoch 없음(옛 클라이언트)
    assert ws.receive_json()["type"] == "player_moved"
    cm.__exit__(None, None, None)

"""입장 후 외형(성별·옷 색) 변경 (ADR-047)."""

import pytest

from tests.room.conftest import join


def _close(*cms):
    for cm in cms:
        cm.__exit__(None, None, None)


def test_join_color_optional(client):
    cm, _, w, _ = join(client, "a")
    assert w["players"][0]["color"] is None  # 없으면 클라이언트가 닉네임 태그로 자동
    _close(cm)


@pytest.mark.parametrize("sent,expected", [
        (3, 3),
        (0, 0), (7, 7), (8, None), (-1, None), ("2", None), (True, None)])
def test_join_color_validation(client, sent, expected):
    sid_cm = client.websocket_connect("/ws/room")
    ws = sid_cm.__enter__()
    import uuid

    ws.send_json({"type": "join", "session_id": str(uuid.uuid4()), "nickname": "a", "color": sent})
    assert ws.receive_json()["players"][0]["color"] == expected
    _close(sid_cm)


def test_appearance_broadcast_to_all(client, clock):
    cm1, a, _, sid1 = join(client, "a")
    cm2, b, _, _ = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    a.send_json({"type": "appearance", "kind": "f", "color": 5})
    for ws in (a, b):
        m = ws.receive_json()
        assert m["type"] == "player_updated"
        assert m["player"]["session_id"] == sid1
        assert (m["player"]["character"], m["player"]["color"]) == ("f", 5)
    _close(cm2, cm1)


def test_appearance_in_snapshot_for_later_joiners(client, clock):
    cm1, a, _, sid1 = join(client, "a")
    a.send_json({"type": "appearance", "kind": "f", "color": 6})
    assert a.receive_json()["type"] == "player_updated"
    cm2, _, w2, _ = join(client, "b")
    mine = next(p for p in w2["players"] if p["session_id"] == sid1)
    assert (mine["character"], mine["color"]) == ("f", 6)
    _close(cm2, cm1)


def test_appearance_invalid_ignored(client, clock):
    cm, a, _, _ = join(client, "a")
    for bad in (
        {"kind": "x", "color": 1},
        {"kind": "m", "color": 8},
        {"kind": "m", "color": -1},
        {"kind": "m", "color": "1"},
        {"kind": "m", "color": True},
        {"kind": "m"},
        {"color": 1},
    ):
        a.send_json({"type": "appearance", **bad})
    # 잘못된 값은 제한 시간도 쓰지 않는다
    a.send_json({"type": "appearance", "kind": "m", "color": 2})
    m = a.receive_json()
    assert m["type"] == "player_updated" and m["player"]["color"] == 2
    _close(cm)


def test_appearance_rate_limited(client, clock):
    cm, a, _, _ = join(client, "a")
    a.send_json({"type": "appearance", "kind": "f", "color": 1})
    assert a.receive_json()["type"] == "player_updated"
    clock.advance(500)
    a.send_json({"type": "appearance", "kind": "f", "color": 2})
    assert a.receive_json() == {"type": "appearance_rejected", "reason": "rate_limited"}
    clock.advance(600)
    a.send_json({"type": "appearance", "kind": "f", "color": 2})
    assert a.receive_json()["player"]["color"] == 2
    _close(cm)


def test_reconnect_keeps_changed_appearance(client, clock):
    cm1, a, _, sid = join(client, "a", character="m")
    a.send_json({"type": "appearance", "kind": "f", "color": 4})
    assert a.receive_json()["type"] == "player_updated"
    cm2, _, w2, _ = join(client, "a", sid=sid, character="m")
    assert w2["you"]["character"] == "f" and w2["players"][0]["color"] == 4
    _close(cm2, cm1)


def test_spectator_appearance_applies_on_promote(client, clock):
    cm1, a, _, sid1 = join(client, "a")
    cm2, b, _, _ = join(client, "b")
    a.receive_json(), a.receive_json()
    cm3, s, _, _ = join(client, "c")
    s.send_json({"type": "appearance", "kind": "f", "color": 7})
    assert s.receive_json()["type"] == "player_updated"  # 본인에게만
    _close(cm1)
    s.receive_json(), s.receive_json()  # player_left, capacity
    s.send_json({"type": "promote"})
    m = s.receive_json()
    assert m["player"]["character"] == "f" and m["player"]["color"] == 7
    _close(cm3, cm2)

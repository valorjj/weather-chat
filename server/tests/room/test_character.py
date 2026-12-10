"""캐릭터 종류(남 m · 여 f) 입장 필드 (ADR-041)."""

import pytest

from tests.room.conftest import join

CASES = [("m", "m"), ("f", "f"), ("x", "m"), ("", "m"), (1, "m"), (None, "m"), ("F", "m")]


@pytest.mark.parametrize("sent,expected", CASES)
def test_character_whitelist(client, sent, expected):
    cm, _, w, _ = join(client, "a", character=sent)
    assert w["you"]["character"] == expected
    assert w["players"][0]["character"] == expected
    cm.__exit__(None, None, None)


def test_missing_character_defaults_to_m(client):
    cm, _, w, _ = join(client, "a")
    assert w["you"]["character"] == "m"
    cm.__exit__(None, None, None)


def test_character_in_snapshot_and_broadcast(client):
    cm1, a, w1, sid1 = join(client, "a", character="f")
    cm2, b, w2, sid2 = join(client, "b", character="m")
    by_sid = {p["session_id"]: p["character"] for p in w2["players"]}
    assert by_sid == {sid1: "f", sid2: "m"}  # 방 상태 스냅샷
    joined = a.receive_json()
    assert joined["type"] == "player_joined"  # 입장 브로드캐스트
    assert joined["player"]["character"] == "m"
    cm2.__exit__(None, None, None)
    cm1.__exit__(None, None, None)


def test_reconnect_keeps_first_character(client):
    cm1, _, w1, sid = join(client, "a", character="f")
    cm2, _, w2, _ = join(client, "a", sid=sid, character="m")  # 같은 세션 재접속
    assert w2["you"]["character"] == "f"
    cm2.__exit__(None, None, None)
    cm1.__exit__(None, None, None)


def test_spectator_character_applies_on_promote(client):
    cm1, a, _, sid1 = join(client, "a")
    cm2, b, _, _ = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    cm3, s, w3, sid3 = join(client, "c", character="f")
    assert w3["you"]["role"] == "spectator" and w3["you"]["character"] == "f"
    assert sid3 not in {p["session_id"] for p in w3["players"]}
    cm1.__exit__(None, None, None)
    assert s.receive_json() == {"type": "player_left", "session_id": sid1}
    assert s.receive_json()["type"] == "capacity"
    s.send_json({"type": "promote"})
    m = s.receive_json()
    assert m["type"] == "promoted"
    assert m["player"]["character"] == "f" and m["you"]["character"] == "f"
    cm3.__exit__(None, None, None)
    cm2.__exit__(None, None, None)

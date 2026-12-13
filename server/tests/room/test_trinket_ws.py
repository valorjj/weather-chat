"""들고 다니는 소품: 소유 확인·방송·초대 방 비움 (ADR-167)."""

import secrets
import uuid

from tests.room.conftest import join, new_sid


def own_key(client) -> tuple[str, str]:
    """수집첩을 만들고 (열쇠, 가진 소품 key)를 돌려준다."""
    key = secrets.token_urlsafe(32)
    r = client.post(
        "/api/reports",
        json={"nickname": "민수", "location_hint": "", "text": "비가 갑자기 와요"},
        headers={"X-Session-Id": str(uuid.uuid4()), "X-Collection-Key": key},
    )
    return key, r.json()["reward"]["trinket"]["key"]


def test_carry_owned_broadcasts_and_not_owned_rejected(client):
    key, owned = own_key(client)
    cm1, a, _, sid1 = join(client, "a")
    cm2, b, w2, sid2 = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    assert all(p["trinket"] is None for p in w2["players"])

    b.send_json({"type": "trinket", "trinket": owned, "collection_key": key})
    for ws in (a, b):
        m = ws.receive_json()
        assert m["type"] == "player_updated" and m["player"]["trinket"] == owned

    # 안 가진 소품: 거절, 상태 불변
    other = next(k for k in ("coffee", "clover", "balloon", "snowman") if k != owned)
    b.send_json({"type": "trinket", "trinket": other, "collection_key": key})
    err = b.receive_json()
    assert err["type"] == "error" and err["code"] == "trinket_not_owned"
    # 열쇠 없이 / 남의 열쇠로 / 모르는 소품도 거절
    for bad in (
        {"trinket": owned},
        {"trinket": owned, "collection_key": secrets.token_urlsafe(32)},
        {"trinket": "not_a_trinket", "collection_key": key},
        {"trinket": 5, "collection_key": key},
        {"trinket": owned, "collection_key": "short"},
    ):
        b.send_json({"type": "trinket", **bad})
        assert b.receive_json()["code"] == "trinket_not_owned"
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_carry_none_clears_without_key_and_rate_limited(client, clock):
    key, owned = own_key(client)
    cm, ws, _, _ = join(client, "a")
    ws.send_json({"type": "trinket", "trinket": owned, "collection_key": key})
    assert ws.receive_json()["player"]["trinket"] == owned
    ws.send_json({"type": "trinket", "trinket": None})  # 너무 잦음
    assert ws.receive_json() == {"type": "trinket_rejected", "reason": "rate_limited"}
    clock.advance(2000)
    ws.send_json({"type": "trinket", "trinket": None})
    assert ws.receive_json()["player"]["trinket"] is None
    cm.__exit__(None, None, None)


def test_invite_room_always_empty(make_client, clock):
    from tests.room.test_invite import bye, create, ij

    c = make_client(INVITE_SWEEP_SECONDS=0, INVITE_CAPACITY=3)
    key, owned = own_key(c)
    inv = create(c).json()
    cm, ws, w, sid = ij(c, inv, trinket=owned, collection_key=key)  # 입장 때 보내도
    assert next(p for p in w["players"] if p["session_id"] == sid)["trinket"] is None
    ws.send_json({"type": "trinket", "trinket": owned, "collection_key": key})  # 중간에 골라도
    m = ws.receive_json()
    assert m["type"] == "player_updated" and m["player"]["trinket"] is None
    bye(cm)


def test_join_with_owned_trinket_and_forged_one(client):
    key, owned = own_key(client)
    sid = new_sid()
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    ws.send_json(
        {
            "type": "join",
            "session_id": sid,
            "nickname": "a",
            "trinket": owned,
            "collection_key": key,
        }
    )
    w = ws.receive_json()
    assert w["players"][0]["trinket"] == owned
    cm.__exit__(None, None, None)

    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    ws.send_json(
        {"type": "join", "session_id": new_sid(), "nickname": "b", "trinket": owned}
    )  # 열쇠 없이 위조
    assert ws.receive_json()["players"][0]["trinket"] is None
    cm.__exit__(None, None, None)


def test_old_welcome_players_have_trinket_field(client):
    cm, _, w, _ = join(client, "a")
    assert "trinket" in w["players"][0]
    cm.__exit__(None, None, None)

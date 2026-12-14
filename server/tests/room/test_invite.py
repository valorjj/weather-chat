"""초대 전용 사내 익명방 (docs/13-invite-office.md, ADR-151·152)."""

import logging
import sqlite3

import pytest
from starlette.websockets import WebSocketDisconnect

from app.config import Settings
from app.room.wardrobe import OFFICE_SUIT, WARDROBE_ASSETS, office_suit_outfit
from tests.room.conftest import new_sid

ORIGIN = "office-teheran"  # 오피스 지구
GU = "gu-jongno"


@pytest.fixture
def now():
    return [1_000_000]


@pytest.fixture
def ic(make_client, now):
    """초대 방 테스트용 클라이언트: 주기 작업 끔, 정원 3, 시계 고정."""
    c = make_client(INVITE_SWEEP_SECONDS=0, INVITE_CAPACITY=3)
    c.app.state.clock = lambda: now[0]
    return c


def create(client, place=ORIGIN, hours=1, sid=None):
    return client.post(
        "/api/invite",
        json={"place_id": place, "hours": hours},
        headers={"X-Session-Id": sid or new_sid()},
    )


def sweep(client):
    client.portal.call(client.app.state.invites.sweep)


def ij(client, inv, nick="민수", sid=None, host=False, **extra):
    """초대 링크로 입장 → (cm, ws, 첫 응답, sid)."""
    sid = sid or new_sid()
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    msg = {"type": "join", "session_id": sid, "nickname": nick, "invite": inv["token"], **extra}
    if host:
        msg["host_key"] = inv["host_key"]
    ws.send_json(msg)
    return cm, ws, ws.receive_json(), sid


def bye(*cms):
    for cm in cms:
        cm.__exit__(None, None, None)


def expect_closed(ws):
    with pytest.raises(WebSocketDisconnect):
        ws.receive_json()


# ---- 생성 ----
def test_create_returns_token_expiry_and_host_key(ic):
    r = create(ic, hours=3)
    assert r.status_code == 201
    b = r.json()
    assert len(b["token"]) >= 22 and len(b["host_key"]) >= 22 and b["token"] != b["host_key"]
    assert b["expires_in_seconds"] == 3 * 3600
    assert b["expires_at"].endswith("Z")
    assert b["place"] == {
        "id": ORIGIN,
        "label": b["place"]["label"],
        "region": b["place"]["region"],
    }
    assert b["capacity"] == 3
    assert create(ic).json()["token"] != b["token"]


@pytest.mark.parametrize("hours", [0, 2, 24, -1])
def test_create_rejects_bad_hours(ic, hours):
    r = create(ic, hours=hours)
    assert r.status_code == 422 and r.json()["detail"] == "invalid_hours"


@pytest.mark.parametrize("place", ["nowhere", "stn-yeoksam", "invite:abc", ""])
def test_create_rejects_bad_place(ic, place):
    r = create(ic, place=place)
    assert r.status_code == 422 and r.json()["detail"] == "invalid_place"


def test_create_needs_session_header_and_valid_body(ic):
    assert ic.post("/api/invite", json={"place_id": ORIGIN, "hours": 1}).status_code == 422
    r = ic.post("/api/invite", json={"place_id": ORIGIN}, headers={"X-Session-Id": new_sid()})
    assert r.status_code == 422


def test_create_accepts_gu_and_city_and_office(ic):
    for place in (GU, "gu-gangnam", "office-teheran"):
        assert create(ic, place=place).status_code == 201


def test_create_rate_limit_per_session_and_recovers(ic, now):
    sid = new_sid()
    for _ in range(3):
        assert create(ic, sid=sid).status_code == 201
    r = create(ic, sid=sid)
    assert r.status_code == 429 and r.json()["detail"] == "rate_limited"
    assert r.json()["retry_after_seconds"] > 0 and "retry-after" in r.headers
    assert create(ic).status_code == 201  # 다른 세션(같은 IP, 한도 10)은 가능
    now[0] += 3601
    assert create(ic, sid=sid).status_code == 201


def test_create_rate_limit_per_ip(make_client):
    c = make_client(INVITE_SWEEP_SECONDS=0, INVITE_CREATES_PER_IP_HOUR=2)
    assert create(c).status_code == 201 and create(c).status_code == 201
    assert create(c).status_code == 429  # 세션이 달라도 같은 IP


def test_invalid_creation_does_not_consume_quota(ic):
    sid = new_sid()
    for _ in range(5):
        assert create(ic, place="x", sid=sid).status_code == 422
    assert create(ic, sid=sid).status_code == 201


def test_global_open_room_cap(make_client):
    c = make_client(INVITE_SWEEP_SECONDS=0, INVITE_MAX_OPEN=2)
    assert create(c).status_code == 201 and create(c).status_code == 201
    r = create(c)
    assert r.status_code == 503 and r.json()["detail"] == "too_many_rooms"


def test_defaults_capacity_is_15():
    assert Settings(_env_file=None).INVITE_CAPACITY == 15


# ---- 입장 ----
def test_join_welcome_has_invite_place_and_host_flag(ic):
    inv = create(ic, place=GU, hours=1).json()
    cm, _, w, _ = ij(ic, inv, host=True)
    assert w["type"] == "welcome"
    assert w["place"]["kind"] == "invite" and w["place"]["id"].startswith("invite:")
    assert w["place"]["region"] == "SEOUL_JONGNO"
    assert w["place"]["report_place_id"] == GU
    assert w["place"]["template"] == "office_floor"
    assert inv["token"] not in str(w) and inv["host_key"] not in str(w)
    assert w["invite"]["is_host"] is True and w["invite"]["expires_at"] == inv["expires_at"]
    assert w["capacity"] == 3
    cm2, _, w2, _ = ij(ic, inv)
    assert w2["invite"]["is_host"] is False
    bye(cm, cm2)


def test_join_wrong_host_key_is_not_host(ic):
    inv = create(ic).json()
    cm, _, w, _ = ij(ic, inv, host_key="x" * 22)
    assert w["invite"]["is_host"] is False
    cm2, _, w2, _ = ij(ic, inv, host_key=12345)
    assert w2["invite"]["is_host"] is False
    bye(cm, cm2)


@pytest.mark.parametrize("token", ["nope", "", 5, ["a"], {"a": 1}])
def test_join_unknown_token(ic, token):
    with ic.websocket_connect("/ws/room") as ws:
        ws.send_json({"type": "join", "session_id": new_sid(), "nickname": "a", "invite": token})
        assert ws.receive_json()["code"] == "invite_not_found"
        expect_closed(ws)


def test_invite_place_id_cannot_be_joined_directly(ic):
    inv = create(ic).json()
    cm, _, w, _ = ij(ic, inv)
    with ic.websocket_connect("/ws/room") as ws:
        ws.send_json(
            {"type": "join", "session_id": new_sid(), "nickname": "a", "place_id": w["place"]["id"]}
        )
        assert ws.receive_json()["code"] == "invalid_place"
    bye(cm)


def test_full_room_and_no_spectators(ic):
    inv = create(ic).json()
    cms = [ij(ic, inv, nick=f"p{i}") for i in range(3)]
    assert all(w["you"]["role"] == "player" for _, _, w, _ in cms)
    cm, ws, msg, _ = ij(ic, inv, nick="late")
    assert msg["type"] == "error" and msg["code"] == "invite_full"
    expect_closed(ws)
    bye(cm, *[c[0] for c in cms])


def test_reconnect_when_full_replaces_connection(ic):
    inv = create(ic).json()
    sid = new_sid()
    first = ij(ic, inv, sid=sid)
    others = [ij(ic, inv, nick=f"p{i}") for i in range(2)]
    cm, _, msg, _ = ij(ic, inv, sid=sid)  # 같은 세션 재접속은 정원과 무관
    assert msg["type"] == "welcome"
    bye(first[0], cm, *[o[0] for o in others])


def test_public_room_unaffected_by_invite_caps(ic):
    from tests.room.conftest import join

    cm, _, w, _ = join(ic, "a")
    assert w["type"] == "welcome" and "invite" not in w and w["capacity"] == 2
    bye(cm)


# ---- 공개 목록 비노출 ----
def test_invite_rooms_hidden_from_public_counts(ic):
    inv = create(ic, place="gu-gangnam").json()
    cm, _, w, _ = ij(ic, inv)
    hub = ic.app.state.hub
    assert w["place"]["id"] in hub.rooms
    assert hub.place_player_counts() == {}
    assert hub.region_player_count(w["place"]["region"]) == 0
    s = ic.get("/api/places/summary").json()
    assert s["places"] == []
    assert all(r["player_count"] == 0 for r in s["regions"])
    bye(cm)


# ---- 정장 강제 ----
def test_suit_enforced_on_join(ic):
    inv = create(ic).json()
    hoodie = {"top": "top_hoodie", "bottom": "bottom_jogger", "hat": "hat_cap", "bag": "bag_tote"}
    cm, ws, w, sid = ij(ic, inv, outfit=hoodie, character="m")
    me = next(p for p in w["players"] if p["session_id"] == sid)
    assert me["outfit"] == {
        "hair": None, "top": "top_suit", "bottom": "bottom_slacks",
        "hat": None, "face": None, "bag": None,
    }  # fmt: skip
    bye(cm)


def test_suit_enforced_on_appearance_change(ic, clock):
    inv = create(ic).json()
    hoodie = {"top": "top_hoodie", "bottom": "bottom_jogger", "hat": "hat_cap", "bag": "bag_tote"}
    cm, ws, _, sid = ij(ic, inv, character="m")
    ws.send_json({"type": "appearance", "kind": "f", "color": 2, "outfit": hoodie})
    msg = ws.receive_json()
    assert msg["type"] == "player_updated"
    assert msg["player"]["character"] == "f"
    assert msg["player"]["outfit"] == office_suit_outfit("f")
    assert msg["player"]["outfit"]["bottom"] == "bottom_slacks"
    clock.advance(2000)
    ws.send_json({"type": "appearance", "kind": "m", "color": 2, "outfit": hoodie})
    assert ws.receive_json()["player"]["outfit"] == office_suit_outfit("m")
    bye(cm)


def test_office_suit_definition_uses_only_existing_items():
    for char in ("m", "f"):
        outfit = office_suit_outfit(char)
        for key in outfit.values():
            if key is not None:
                assert key in WARDROBE_ASSETS and char in WARDROBE_ASSETS[key][1]
    assert office_suit_outfit("m") == {
        "hair": None,
        "top": "top_suit",
        "bottom": "bottom_slacks",
        "hat": None,
        "face": None,
        "bag": None,
    }
    assert office_suit_outfit("f") == office_suit_outfit("m")  # T74: 여자용 top_suit 가 생겼다
    assert set(OFFICE_SUIT) <= {"top", "bottom"}


# ---- 만료 ----
def until(ws, kind):
    """kind 메시지가 올 때까지 읽는다(그 사이 입장·채팅 알림은 건너뜀)."""
    while (m := ws.receive_json())["type"] != kind:
        pass
    return m


def test_expiry_warning_then_close_discards_room(ic, now):
    inv = create(ic, hours=1).json()
    cm1, a, _, _ = ij(ic, inv, host=True)
    cm2, b, _, sid2 = ij(ic, inv, nick="b")
    a.send_json({"type": "chat", "text": "안녕"})
    until(a, "chat")
    hub = ic.app.state.hub
    room = next(r for k, r in hub.rooms.items() if k.startswith("invite:"))

    now[0] += 3600 - 300
    sweep(ic)
    assert until(a, "invite_expiring")["seconds_left"] == 300
    until(b, "invite_expiring")

    now[0] += 300
    sweep(ic)
    for ws in (a, b):
        assert until(ws, "invite_closed")["reason"] == "expired"
        expect_closed(ws)
    assert not any(k.startswith("invite:") for k in hub.rooms)
    assert sid2 not in hub._session_place and room.closed and not room._chat_log
    cm3, _, msg, _ = ij(ic, inv)
    assert msg["code"] == "invite_expired"
    bye(cm1, cm2, cm3)


def test_warning_sent_once_at_five_minutes(ic, now):
    inv = create(ic, hours=1).json()
    cm, a, _, _ = ij(ic, inv)
    now[0] += 3600 - 400
    sweep(ic)  # 아직 5분 전이 아니다
    now[0] += 100
    sweep(ic)
    m = a.receive_json()
    assert m["type"] == "invite_expiring" and m["seconds_left"] == 300
    assert m["expires_at"] == inv["expires_at"]
    sweep(ic)
    now[0] += 299
    sweep(ic)
    a.send_json({"type": "chat", "text": "x"})
    assert a.receive_json()["type"] == "chat"  # 경고 반복 없이 다음 메시지가 채팅
    bye(cm)


def test_expired_before_sweep_is_rejected_and_unknown_stays_not_found(ic, now):
    inv = create(ic, hours=1).json()
    now[0] += 3600
    cm, _, msg, _ = ij(ic, inv)
    assert msg["code"] == "invite_expired"
    bye(cm)


def test_close_clears_chat_history(ic, now):
    inv = create(ic, hours=1).json()
    cm, a, _, _ = ij(ic, inv, host=True)
    a.send_json({"type": "chat", "text": "비밀얘기"})
    a.receive_json()
    hub = ic.app.state.hub
    room = next(r for k, r in hub.rooms.items() if k.startswith("invite:"))
    assert room._chat_log
    now[0] += 3600
    sweep(ic)
    assert not room._chat_log and room.member_count == 0 and room.closed
    bye(cm)


# ---- 방장 ----
def test_host_kick_blocks_reentry_by_session(ic):
    inv = create(ic).json()
    cm1, h, _, hsid = ij(ic, inv, host=True)
    cm2, v, _, vsid = ij(ic, inv, nick="v")
    cm3, o, _, _ = ij(ic, inv, nick="o")
    h.receive_json(), h.receive_json(), h.receive_json(), h.receive_json()
    h.send_json({"type": "kick", "session_id": vsid})
    kicked = v.receive_json()
    while kicked.get("type") != "error":
        kicked = v.receive_json()
    assert kicked["code"] == "invite_kicked"
    expect_closed(v)
    assert h.receive_json() == {"type": "player_left", "session_id": vsid}
    # 같은 세션 재입장 차단, 다른 세션은 가능(자리가 났으므로)
    cm4, _, msg, _ = ij(ic, inv, sid=vsid)
    assert msg["code"] == "invite_kicked"
    cm5, _, ok, _ = ij(ic, inv, nick="new")
    assert ok["type"] == "welcome"
    bye(cm1, cm2, cm3, cm4, cm5)


def test_non_host_cannot_kick_or_close(ic):
    inv = create(ic).json()
    cm1, h, _, hsid = ij(ic, inv, host=True)
    cm2, m, _, _ = ij(ic, inv, nick="m")
    m.send_json({"type": "kick", "session_id": hsid})
    while (e := m.receive_json())["type"] != "error":
        pass
    assert e["code"] == "not_host"
    m.send_json({"type": "close_room"})
    assert m.receive_json()["code"] == "not_host"
    hub = ic.app.state.hub
    assert any(k.startswith("invite:") for k in hub.rooms)
    bye(cm1, cm2)


def test_forged_host_flag_in_other_fields_is_ignored(ic):
    inv = create(ic).json()
    cm, ws, w, _ = ij(ic, inv, is_host=True, host=False)
    assert w["invite"]["is_host"] is False
    ws.send_json({"type": "close_room"})
    assert ws.receive_json()["code"] == "not_host"
    bye(cm)


def test_host_kick_invalid_targets(ic):
    inv = create(ic).json()
    cm, h, _, hsid = ij(ic, inv, host=True)
    for target in (hsid, "zzz", None, 5, new_sid()):
        h.send_json({"type": "kick", "session_id": target})
        assert h.receive_json()["code"] == "invalid_target"
    bye(cm)


def test_kick_in_public_room_is_not_host(client):
    from tests.room.conftest import join

    cm, ws, _, sid = join(client, "a")
    ws.send_json({"type": "kick", "session_id": sid})
    assert ws.receive_json()["code"] == "not_host"
    ws.send_json({"type": "close_room"})
    assert ws.receive_json()["code"] == "not_host"
    bye(cm)


def test_host_close_early(ic):
    inv = create(ic).json()
    cm1, h, _, _ = ij(ic, inv, host=True)
    cm2, m, _, _ = ij(ic, inv, nick="m")
    h.receive_json(), h.receive_json()
    h.send_json({"type": "close_room"})
    for ws in (h, m):
        while (msg := ws.receive_json())["type"] != "invite_closed":
            pass
        assert msg["reason"] == "closed_by_host"
        expect_closed(ws)
    hub = ic.app.state.hub
    assert not any(k.startswith("invite:") for k in hub.rooms) and hub._session_place == {}
    cm3, _, msg, _ = ij(ic, inv)
    assert msg["code"] == "invite_closed"
    bye(cm1, cm2, cm3)


def test_room_survives_host_leaving_and_host_can_return(ic):
    inv = create(ic).json()
    cm1, h, _, hsid = ij(ic, inv, host=True)
    cm2, m, _, _ = ij(ic, inv, nick="m")
    bye(cm1)
    hub = ic.app.state.hub
    assert any(k.startswith("invite:") for k in hub.rooms)
    m.send_json({"type": "close_room"})  # 방장이 없으니 아무도 닫을 수 없다
    while (e := m.receive_json())["type"] != "error":
        pass
    assert e["code"] == "not_host"
    cm3, _, w, _ = ij(ic, inv, sid=hsid, host=True)  # 방장 키로 돌아오면 권한을 되찾는다
    assert w["invite"]["is_host"] is True
    bye(cm2, cm3)


def test_empty_invite_room_is_not_reaped(ic):
    inv = create(ic).json()
    cm, _, w, _ = ij(ic, inv)
    bye(cm)
    hub = ic.app.state.hub
    hub.idle_reap_seconds = 0
    assert hub.reap() == [] and w["place"]["id"] in hub.rooms


# ---- 제보 ----
def test_report_goes_to_origin_region_without_room_id(ic, tmp_path):
    inv = create(ic, place=GU).json()
    cm, ws, w, _ = ij(ic, inv)
    pid = w["place"]["id"]
    r = ic.post(
        "/api/reports",
        json={"nickname": "제보", "location_hint": "", "text": "비가 갑자기 와요", "place_id": GU},
        headers={"X-Session-Id": new_sid()},
    )
    assert r.status_code == 201
    got = ws.receive_json()
    assert got["type"] == "report_added"  # 고른 지역 방(초대 방 포함)에 방송된다
    r2 = ic.post(
        "/api/reports",
        json={"nickname": "제보", "location_hint": "", "text": "x", "place_id": pid},
        headers={"X-Session-Id": new_sid()},
    )
    assert r2.status_code == 422  # 방 id 로는 제보할 수 없다
    db = sqlite3.connect(ic.app.state.settings.SQLITE_PATH)
    dump = "\n".join(str(row) for row in db.execute("SELECT * FROM reports"))
    db.close()
    assert pid not in dump and inv["token"] not in dump and "invite" not in dump.lower()
    assert GU in dump
    bye(cm)


# ---- 로그 위생 ----
def test_no_chat_text_or_token_in_logs(ic, now, caplog):
    caplog.set_level(logging.DEBUG)
    inv = create(ic, hours=1).json()
    secret_chat = "절대로로그에남으면안되는대화"
    cm1, a, _, _ = ij(ic, inv, host=True)
    cm2, b, _, vsid = ij(ic, inv, nick="b")
    a.receive_json(), a.receive_json()
    a.send_json({"type": "chat", "text": secret_chat})
    assert a.receive_json()["type"] == "chat"
    a.send_json({"type": "kick", "session_id": vsid})
    ij(ic, inv, sid=vsid)[0].__exit__(None, None, None)
    now[0] += 3600
    sweep(ic)
    bye(cm1, cm2)
    log = caplog.text
    assert secret_chat not in log
    assert inv["token"] not in log and inv["host_key"] not in log
    assert "초대 방 열림" in log and "초대 방 닫힘" in log  # 방 id 만 남는다


def test_access_log_redacts_invite_token(ic):
    from app.main import _RedactInviteToken

    rec = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0,
        '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5", "GET", "/?invite=SECRETTOKEN_abc-1&x=2", "1.1", 200), None,
    )  # fmt: skip
    assert _RedactInviteToken().filter(rec)
    out = rec.getMessage()
    assert "SECRETTOKEN" not in out and "invite=<redacted>&x=2" in out

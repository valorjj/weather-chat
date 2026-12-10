"""꾸미기 옷차림 outfit 서버 지원 (ADR-073 서버 단계)."""

import re
from pathlib import Path

from app.room.wardrobe import PARTS, WARDROBE_ASSETS, normalize_outfit
from tests.room.conftest import new_sid

GANGNAM, JONGNO = "gu-gangnam", "gu-jongno"
FULL = {
    "top": "top_padding", "bottom": "bottom_jogger", "hat": "hat_beanie", "bag": "bag_briefcase",
}  # fmt: skip
NONE = {p: None for p in PARTS}
ASSET_DIR = Path(__file__).resolve().parents[3] / "client" / "public" / "assets" / "wardrobe"


def _join(client, nick, **extra):
    sid = extra.pop("sid", None) or new_sid()
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    ws.send_json({"type": "join", "session_id": sid, "nickname": nick, **extra})
    return cm, ws, ws.receive_json(), sid


def _mine(w, sid):
    return next(p for p in w["players"] if p["session_id"] == sid)


def _close(*cms):
    for cm in cms:
        cm.__exit__(None, None, None)


# ---------------------------------------------------------------- 허용 목록 = 에셋 폴더
def test_allowlist_matches_client_asset_folder():
    found: dict[str, tuple[str, set[str]]] = {}
    for f in ASSET_DIR.glob("*/*.png"):
        m = re.fullmatch(r"(?P<key>[a-z]+_[a-z]+)_(?P<sex>[mf])", f.stem)
        if m:  # `_sit` 앉기 시트는 정규식에 안 걸림
            part, sexes = found.setdefault(m["key"], (f.parent.name, set()))
            sexes.add(m["sex"])
    assert found, "에셋 폴더를 찾지 못함"
    assert {k: (p, frozenset(s)) for k, (p, s) in found.items()} == WARDROBE_ASSETS


def test_normalize_outfit_unit():
    assert normalize_outfit(FULL, "m") == FULL
    assert normalize_outfit(FULL, "f") == {**FULL, "bottom": None}  # 트레이닝 바지는 남 에셋만
    assert normalize_outfit(None, "m") == NONE
    assert normalize_outfit("top_padding", "m") == NONE
    assert normalize_outfit({"top": "hat_beanie", "hat": 3, "bag": ["bag_briefcase"]}, "m") == NONE
    assert normalize_outfit({"top": "nope", "extra": "top_padding"}, "m") == NONE


# ---------------------------------------------------------------- 전달
def test_join_outfit_in_welcome_and_player_joined(client):
    cm1, a, _, _ = _join(client, "a")
    cm2, b, w2, sid2 = _join(client, "b", character="m", outfit=FULL)
    assert _mine(w2, sid2)["outfit"] == FULL
    m = a.receive_json()
    assert m["type"] == "player_joined" and m["player"]["outfit"] == FULL
    _close(cm2, cm1)


def test_join_without_outfit_is_all_null(client):
    cm, _, w, sid = _join(client, "a")  # 구버전 클라이언트
    assert _mine(w, sid)["outfit"] == NONE
    _close(cm)


def test_join_unknown_and_other_sex_normalized_per_slot(client):
    bad = {"top": "top_padding", "bottom": "bottom_jogger", "hat": "hat_nope", "bag": 7, "x": 1}
    cm, _, w, sid = _join(client, "a", character="f", outfit=bad)
    assert _mine(w, sid)["outfit"] == {**NONE, "top": "top_padding"}
    _close(cm)
    cm, _, w, sid = _join(client, "b", outfit=["top_padding"])
    assert _mine(w, sid)["outfit"] == NONE
    _close(cm)


def test_appearance_outfit_broadcast_and_snapshot(client, clock):
    cm1, a, _, sid1 = _join(client, "a")
    cm2, b, _, _ = _join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    a.send_json({"type": "appearance", "kind": "m", "color": 2, "outfit": FULL})
    for ws in (a, b):
        m = ws.receive_json()
        assert m["type"] == "player_updated" and m["player"]["outfit"] == FULL
    cm3, _, w3, _ = _join(client, "c")  # 정원 2라 관람자지만 스냅샷은 같다
    assert _mine(w3, sid1)["outfit"] == FULL
    _close(cm3, cm2, cm1)


def test_appearance_unknown_key_normalized_not_rejected(client, clock):
    cm, a, _, _ = _join(client, "a")
    a.send_json(
        {
            "type": "appearance",
            "kind": "m",
            "color": 1,
            "outfit": {"top": "top_padding", "hat": "hat_bogus", "bag": "top_padding"},
        }
    )
    m = a.receive_json()
    assert m["player"]["outfit"] == {"top": "top_padding", "bottom": None, "hat": None, "bag": None}
    _close(cm)


def test_appearance_sex_change_drops_other_sex_items(client, clock):
    cm, a, _, _ = _join(client, "a", character="m", outfit=FULL)
    a.send_json({"type": "appearance", "kind": "f", "color": 1, "outfit": FULL})
    assert a.receive_json()["player"]["outfit"] == {**FULL, "bottom": None}
    clock.advance(1500)
    # outfit 없이 성별만 바꾸면(구버전) 기존 값 유지하되 그 성별에 없는 옷은 빠진다
    a.send_json({"type": "appearance", "kind": "m", "color": 1})
    assert a.receive_json()["player"]["outfit"] == {**FULL, "bottom": None}
    clock.advance(1500)
    a.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": FULL})
    assert a.receive_json()["player"]["outfit"] == FULL
    clock.advance(1500)
    a.send_json({"type": "appearance", "kind": "f", "color": 1})  # outfit 생략 + 성별 변경
    assert a.receive_json()["player"]["outfit"] == {**FULL, "bottom": None}
    _close(cm)


def test_appearance_without_outfit_keeps_value(client, clock):
    cm, a, _, _ = _join(client, "a", outfit=FULL)
    a.send_json({"type": "appearance", "kind": "m", "color": 4})
    assert a.receive_json()["player"]["outfit"] == FULL
    clock.advance(1500)
    a.send_json({"type": "appearance", "kind": "m", "color": 4, "outfit": NONE})
    assert a.receive_json()["player"]["outfit"] == NONE  # 명시적으로 벗기기
    _close(cm)


def test_appearance_rate_limit_still_applies_to_outfit(client, clock):
    cm, a, _, _ = _join(client, "a")
    a.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": FULL})
    assert a.receive_json()["type"] == "player_updated"
    clock.advance(500)
    a.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": NONE})
    assert a.receive_json() == {"type": "appearance_rejected", "reason": "rate_limited"}
    assert client.app.state.room._members[next(iter(client.app.state.room._members))].outfit == FULL
    _close(cm)


def test_spectator_outfit_only_to_self(client, clock):
    cm1, a, _, _ = _join(client, "a")
    cm2, b, _, _ = _join(client, "b")
    cm3, s, w3, _ = _join(client, "s", outfit=FULL)
    assert w3["you"]["role"] == "spectator"
    a.receive_json(), a.receive_json()  # player_joined(b), capacity
    s.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": FULL})
    m = s.receive_json()
    assert m["type"] == "player_updated" and m["player"]["outfit"] == FULL
    # 플레이어에게는 아무것도 가지 않는다: 다음 메시지가 곧바로 b의 채팅이어야 한다
    b.send_json({"type": "chat", "text": "안녕"})
    assert a.receive_json()["type"] == "chat"
    # 관람자는 플레이어 목록에 없다
    assert all(p["nickname"] != "s" for p in w3["players"])
    _close(cm3, cm2, cm1)


def test_promoted_carries_outfit(client, clock):
    cm1, a, _, _ = _join(client, "a")
    cm2, b, _, _ = _join(client, "b")
    cm3, s, _, sid3 = _join(client, "s", outfit=FULL)
    a.receive_json(), a.receive_json()
    cm2.__exit__(None, None, None)  # 자리가 남
    a.receive_json()  # player_left 등
    s.receive_json()
    s.send_json({"type": "promote"})
    got = []
    for _ in range(4):
        m = s.receive_json()
        got.append(m)
        if m["type"] == "promoted":
            break
    promoted = next(m for m in got if m["type"] == "promoted")
    assert promoted["player"]["outfit"] == FULL
    seen = []
    for _ in range(4):
        m = a.receive_json()
        seen.append(m)
        if m["type"] == "player_joined":
            break
    assert next(m for m in seen if m["type"] == "player_joined")["player"]["outfit"] == FULL
    _close(cm3, cm1)


def test_outfit_not_sent_to_other_room(client, clock):
    cm1, a, _, _ = _join(client, "a", place_id=GANGNAM)
    cm2, b, w2, _ = _join(client, "b", place_id=JONGNO)
    assert len(w2["players"]) == 1
    a.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": FULL})
    assert a.receive_json()["player"]["outfit"] == FULL
    b.send_json({"type": "chat", "text": "종로"})
    m = b.receive_json()  # 강남의 player_updated가 섞였다면 이 메시지가 아니다
    assert m["type"] == "chat"
    cm3, _, w3, _ = _join(client, "c", place_id=JONGNO)
    assert all(p["outfit"] == NONE for p in w3["players"])
    _close(cm3, cm2, cm1)


def test_reconnect_keeps_outfit(client, clock):
    cm1, a, _, sid = _join(client, "a", outfit=FULL)
    cm2, a2, w, _ = _join(client, "a", sid=sid)  # 재접속, join에 outfit 없음
    assert _mine(w, sid)["outfit"] == FULL
    _close(cm2)
    try:
        cm1.__exit__(None, None, None)
    except Exception:
        pass

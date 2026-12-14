"""꾸미기 옷차림 outfit 서버 지원 (ADR-073 서버 단계)."""

import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from app.room.wardrobe import PARTS, WARDROBE_ASSETS, normalize_outfit
from tests.room.conftest import new_sid

GANGNAM, JONGNO = "gu-gangnam", "gu-jongno"
FULL = {
    "hair": None, "top": "top_padding", "bottom": "bottom_shorts", "hat": "hat_beanie",
    "face": "glasses_horn", "bag": "bag_briefcase",
}  # fmt: skip
NONE = {p: None for p in PARTS}
ASSET_DIR = Path(__file__).resolve().parents[3] / "client" / "public" / "assets" / "wardrobe"
CHAR_DIR = ASSET_DIR.parent / "characters"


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
    # 헤어스타일(T86)은 characters/<키>/ 몸 시트: 성별은 폴더 안 파일 이름(m_ / f_)
    for d in CHAR_DIR.iterdir():
        if d.is_dir() and not d.name.endswith("_hat"):
            sexes = {f.name[0] for f in d.glob("*.png")}
            found[d.name] = ("hair", sexes)
    assert {k: (p, frozenset(s)) for k, (p, s) in found.items()} == WARDROBE_ASSETS


def test_normalize_outfit_unit():
    assert normalize_outfit(FULL, "m") == FULL
    assert normalize_outfit(FULL, "f") == {**FULL, "bottom": None}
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
    bad = {"top": "top_padding", "bottom": "bottom_shorts", "hat": "hat_nope", "bag": 7, "x": 1}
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
    assert m["player"]["outfit"] == {**NONE, "top": "top_padding"}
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


# ---------------------------------------------------------------- 겨울 한정(T62): KST 12/1 ~ 1/15
def _kst(*args):
    return datetime(*args, tzinfo=timezone(timedelta(hours=9)))


def test_winter_only_keys_are_in_allowlist():
    from app.room.wardrobe import WINTER_ONLY

    assert WINTER_ONLY == {"top_knit", "hat_santa", "hat_reindeer"}
    assert WINTER_ONLY <= set(WARDROBE_ASSETS)


def test_seasonal_boundaries_kst():
    from datetime import datetime

    from app.room.wardrobe import WINTER_ONLY, is_seasonal_available

    cases = [
        (_kst(2026, 11, 30, 23, 59), False),
        (_kst(2026, 12, 1, 0, 0), True),
        (_kst(2026, 12, 31, 23, 59, 59), True),
        (_kst(2027, 1, 1, 0, 0), True),  # 연도 넘김
        (_kst(2027, 1, 15, 23, 59, 59), True),
        (_kst(2027, 1, 16, 0, 0), False),
        (_kst(2027, 7, 1, 12, 0), False),
        (datetime(2026, 11, 30, 14, 59, tzinfo=UTC), False),  # = KST 11/30 23:59
        (datetime(2026, 11, 30, 15, 0, tzinfo=UTC), True),  # = KST 12/1 00:00
        (datetime(2027, 1, 15, 14, 59, tzinfo=UTC), True),  # = KST 1/15 23:59
        (datetime(2027, 1, 15, 15, 0, tzinfo=UTC), False),  # = KST 1/16 00:00
    ]
    for now, want in cases:
        for key in WINTER_ONLY:
            assert is_seasonal_available(key, now) is want, (key, now)
    assert is_seasonal_available("top_padding", _kst(2027, 7, 1)) is True  # 한정이 아닌 옷은 언제나
    assert is_seasonal_available("hat_santa") in (True, False)  # now 생략 = 현재 시각


def test_normalize_outfit_drops_winter_items_out_of_season_only():
    winter = {
        "hair": None, "top": "top_knit", "bottom": "bottom_slacks", "hat": "hat_santa",
        "face": "glasses_sun", "bag": "bag_tote",
    }  # fmt: skip
    assert normalize_outfit(winter, "m", _kst(2026, 12, 15)) == winter
    assert normalize_outfit(winter, "f", _kst(2027, 1, 15, 23, 59)) == winter
    out = normalize_outfit(winter, "m", _kst(2027, 1, 16))
    # 그 칸만 기본으로
    assert out == {**winter, "top": None, "hat": None}  # 한정 아닌 안경은 그대로
    assert normalize_outfit({"hat": "hat_reindeer"}, "f", _kst(2026, 11, 30, 23, 59))["hat"] is None


def test_join_out_of_season_winter_outfit_becomes_default(client, monkeypatch):
    import app.room.wardrobe as wm

    real = wm.is_seasonal_available
    summer = _kst(2027, 7, 1)
    monkeypatch.setattr(wm, "is_seasonal_available", lambda key, now=None: real(key, summer))
    worn = {"top": "top_knit", "hat": "hat_santa", "bag": "bag_tote"}
    cm, _, w, sid = _join(client, "a", character="m", outfit=worn)
    assert _mine(w, sid)["outfit"] == {**NONE, "bag": "bag_tote"}
    _close(cm)


# ---------------------------------------------------------------- 안경(face, T84)
def test_glasses_face_part_normalize():
    assert "face" in PARTS
    assert normalize_outfit({"face": "glasses_sun"}, "m")["face"] == "glasses_sun"
    assert normalize_outfit({"face": "glasses_heart"}, "f")["face"] == "glasses_heart"  # 남녀 공용
    assert normalize_outfit({"face": "hat_cap"}, "m")["face"] is None  # 다른 부위 키
    assert normalize_outfit({"hat": "glasses_round"}, "m")["hat"] is None
    assert normalize_outfit({"face": "glasses_nope"}, "m")["face"] is None
    assert normalize_outfit({"face": 3}, "m")["face"] is None


def test_old_client_outfit_without_face_is_compatible():
    # face 없는 옛 클라이언트
    old = {"top": "top_padding", "bottom": None, "hat": "hat_beanie", "bag": None}
    assert normalize_outfit(old, "m") == {**NONE, "top": "top_padding", "hat": "hat_beanie"}


# ---------------------------------------------------------------- 헤어스타일(hair, T86, ADR-171)
def test_hair_part_normalize():
    assert PARTS[0] == "hair"
    assert normalize_outfit({"hair": "hair_curly"}, "m")["hair"] == "hair_curly"
    assert normalize_outfit({"hair": "hair_long"}, "f")["hair"] == "hair_long"
    assert (
        normalize_outfit({"hair": "hair_long"}, "m")["hair"] is None
    )  # 성별이 안 맞는 스타일은 기본 머리
    assert normalize_outfit({"hair": "hair_buzz"}, "f")["hair"] is None
    assert normalize_outfit({"hair": "hair_nope"}, "f")["hair"] is None
    assert normalize_outfit({"hair": "hat_cap"}, "m")["hair"] is None  # 다른 부위 키
    assert normalize_outfit({"hat": "hair_buzz"}, "m")["hat"] is None
    assert normalize_outfit({"hair": 3}, "m")["hair"] is None


def test_old_client_outfit_without_hair_is_compatible():
    old = {"top": "top_padding", "bottom": None, "hat": "hat_beanie", "face": None, "bag": None}
    assert normalize_outfit(old, "m") == {**NONE, "top": "top_padding", "hat": "hat_beanie"}


def test_hair_is_relayed_and_reset_on_sex_change(client):
    cm1, a, w1, sid1 = _join(
        client, "a", character="f", outfit={"hair": "hair_bun", "hat": "hat_cap"}
    )
    try:
        assert _mine(w1, sid1)["outfit"] == {**NONE, "hair": "hair_bun", "hat": "hat_cap"}
        a.send_json({"type": "appearance", "kind": "m", "color": 1, "outfit": {"hair": "hair_bun"}})
        assert (
            a.receive_json()["player"]["outfit"]["hair"] is None
        )  # 남자로 바꾸면 여자 스타일은 기본
    finally:
        _close(cm1)
    cm2, _, w2, sid2 = _join(client, "b", character="m", outfit={"hair": "hair_side"})
    assert _mine(w2, sid2)["outfit"]["hair"] == "hair_side"
    _close(cm2)

"""채팅 기록 (ADR-051): 최근 100개·30분 메모리 링버퍼, welcome.recent_chat."""

from app.room.manager import CHAT_LOG_MAX, CHAT_LOG_TTL_S
from tests.room.conftest import join


def _say(ws, clock, text):
    clock.advance(1500)  # 채팅 간격 제한(기본 1초) 통과
    ws.send_json({"type": "chat", "text": text})
    return ws.receive_json()


def test_welcome_has_empty_recent_chat_initially(client):
    cm, _, w, _ = join(client, "a")
    assert w["recent_chat"] == []
    cm.__exit__(None, None, None)


def test_chat_broadcast_has_ts_and_new_joiner_sees_history(client, clock):
    room = client.app.state.room
    now = [1_700_000_000.0]
    room._wall_clock_s = lambda: now[0]
    cm1, a, _, sid1 = join(client, "a")
    m = _say(a, clock, "안녕")
    assert m["ts"] == "2023-11-14T22:13:20Z"
    now[0] += 5
    _say(a, clock, "추워요")
    cm1.__exit__(None, None, None)  # 퇴장해도 기록은 남는다
    cm2, _, w, _ = join(client, "b")
    assert [c["text"] for c in w["recent_chat"]] == ["안녕", "추워요"]
    first = w["recent_chat"][0]
    assert first["session_id"] == sid1 and first["nickname"].startswith("a#")
    assert first["ts"] == "2023-11-14T22:13:20Z"
    cm2.__exit__(None, None, None)


def test_rejected_chat_is_not_logged(client, clock):
    cm1, a, _, _ = join(client, "a")
    clock.advance(1500)
    a.send_json({"type": "chat", "text": "카톡 주세요"})
    assert a.receive_json()["type"] == "chat_rejected"
    a.send_json({"type": "chat", "text": "   "})
    assert a.receive_json()["type"] == "chat_rejected"
    cm2, _, w, _ = join(client, "b")
    assert w["recent_chat"] == []
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_keeps_only_last_30(client, clock):
    cm1, a, _, _ = join(client, "a")
    for i in range(CHAT_LOG_MAX + 5):
        _say(a, clock, f"m{i}")
    cm2, _, w, _ = join(client, "b")
    texts = [c["text"] for c in w["recent_chat"]]
    assert len(texts) == CHAT_LOG_MAX
    assert texts[0] == "m5" and texts[-1] == f"m{CHAT_LOG_MAX + 4}"
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)


def test_drops_entries_older_than_30_minutes(client, clock):
    room = client.app.state.room
    now = [2_000_000_000.0]
    room._wall_clock_s = lambda: now[0]
    cm1, a, _, _ = join(client, "a")
    _say(a, clock, "옛날 글")
    now[0] += CHAT_LOG_TTL_S - 1
    _say(a, clock, "최근 글")
    now[0] += 2  # 첫 글은 30분 + 1초 지남
    cm2, _, w, _ = join(client, "b")
    assert [c["text"] for c in w["recent_chat"]] == ["최근 글"]
    cm1.__exit__(None, None, None)
    cm2.__exit__(None, None, None)

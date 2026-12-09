import re
import uuid

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.nickname import NicknameTagger, load_or_create_secret, valid_input_nickname

TAG = re.compile(r"^[0-9a-f]{4}$")


def test_tag_deterministic_and_hex4():
    t = NicknameTagger(b"s")
    sid = str(uuid.uuid4())
    assert t.tag(sid) == t.tag(sid)
    assert TAG.match(t.tag(sid))
    assert t.display_name("비오는날", sid) == f"비오는날#{t.tag(sid)}"


def test_different_sessions_mostly_differ_and_secret_matters():
    t = NicknameTagger(b"s")
    tags = {t.tag(str(uuid.uuid4())) for _ in range(50)}
    assert len(tags) > 40  # 충돌은 허용하지만 대부분 다르다
    sid = str(uuid.uuid4())
    assert NicknameTagger(b"a").tag(sid) != NicknameTagger(b"b").tag(sid)


def test_valid_input_nickname():
    assert valid_input_nickname("민수")
    assert valid_input_nickname("가" * 10)
    assert not valid_input_nickname("")
    assert not valid_input_nickname("가" * 11)
    assert not valid_input_nickname("a#3f2a")
    assert not valid_input_nickname("#")


def test_secret_configured_wins(tmp_path):
    p = tmp_path / "sec"
    assert load_or_create_secret(" abc ", p) == b"abc"
    assert not p.exists()


def test_secret_file_created_and_reused(tmp_path):
    p = tmp_path / "sub" / "sec"
    first = load_or_create_secret("", p)
    assert p.exists() and len(first) >= 32
    assert (p.stat().st_mode & 0o777) == 0o600
    assert load_or_create_secret("", p) == first  # 재시작해도 같은 값
    assert NicknameTagger(first).tag("x") == NicknameTagger(load_or_create_secret("", p)).tag("x")


def _client(tmp_path):
    s = Settings(
        _env_file=None, USE_FAKE_REDIS=True, SQLITE_PATH=tmp_path / "t.db",
        BOARD_REFRESH_SECONDS=0, NICKNAME_TAG_SECRET="k",
    )  # fmt: skip
    return TestClient(create_app(s))


def _join(c, nick, sid):
    cm = c.websocket_connect("/ws/room")
    ws = cm.__enter__()
    ws.send_json({"type": "join", "session_id": sid, "nickname": nick})
    return cm, ws, ws.receive_json()


def test_ws_welcome_has_tag_and_same_on_reconnect(tmp_path):
    sid = str(uuid.uuid4())
    with _client(tmp_path) as c:
        tagger = c.app.state.tagger
        cm, ws, w = _join(c, "민수", sid)
        assert w["you"]["nickname"] == f"민수#{tagger.tag(sid)}"
        assert w["players"][0]["nickname"] == w["you"]["nickname"]
        ws.send_json({"type": "chat", "text": "안녕"})
        msgs = [ws.receive_json() for _ in range(1)]
        assert msgs[0]["nickname"] == w["you"]["nickname"]
        cm.__exit__(None, None, None)
        cm2, _, w2 = _join(c, "민수", sid)
        assert w2["you"]["nickname"] == w["you"]["nickname"]
        cm2.__exit__(None, None, None)
        cm3, _, w3 = _join(c, "민수", str(uuid.uuid4()))
        assert w3["you"]["nickname"].startswith("민수#")
        cm3.__exit__(None, None, None)


def test_ws_rejects_hash_in_nickname(tmp_path):
    with _client(tmp_path) as c:
        cm, ws, w = _join(c, "a#3f2a", str(uuid.uuid4()))
        assert w["code"] == "invalid_nickname"
        cm.__exit__(None, None, None)


def test_report_stores_and_broadcasts_tagged_nickname(tmp_path):
    sid = str(uuid.uuid4())
    with _client(tmp_path) as c:
        tagger = c.app.state.tagger
        r = c.post(
            "/api/reports",
            headers={"X-Session-Id": sid},
            json={"nickname": "제보", "location_hint": "", "text": "비가 갑자기 와요"},
        )
        assert r.status_code == 201
        board = c.get("/api/board").json()
        assert board["recent_reports"][0]["nickname"] == f"제보#{tagger.tag(sid)}"
        bad = c.post(
            "/api/reports",
            headers={"X-Session-Id": str(uuid.uuid4())},
            json={"nickname": "a#1234", "location_hint": "", "text": "비가 와요"},
        )
        assert bad.status_code == 422 and bad.json()["detail"] == "invalid_nickname"

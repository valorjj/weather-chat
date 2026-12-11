"""건의함 API (docs/11-feedback-board.md, ADR-121)."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

T0 = 1_800_000_000
ADMIN = "a" * 64


class Clock:
    def __init__(self) -> None:
        self.now = T0

    def __call__(self) -> int:
        return self.now


def make_client(tmp_path, token: str = ADMIN):
    settings = Settings(
        _env_file=None, USE_FAKE_REDIS=True, SQLITE_PATH=tmp_path / "t.db", BOARD_ADMIN_TOKEN=token
    )
    app = create_app(settings)
    clock = Clock()
    app.state.clock = clock
    return app, clock


@pytest.fixture
def env(tmp_path):
    app, clock = make_client(tmp_path)
    with TestClient(app) as c:
        yield c, clock


@pytest.fixture
def c(env):
    return env[0]


@pytest.fixture
def clock(env):
    return env[1]


def ip(n: int = 1) -> dict:
    return {"CF-Connecting-IP": f"203.0.113.{n}"}


def admin(n: int = 9) -> dict:
    return {**ip(n), "X-Board-Key": ADMIN}


def post_body(**kw) -> dict:
    return {
        "category": "feature",
        "title": "다크 모드",
        "body": "밤에 눈이 부셔요",
        "nickname": "민수",
        "password": "1234",
        **kw,
    }


def new_post(c, clock, n=1, **kw) -> dict:
    clock.now += 61  # 도배 방지(1분 1개)를 넘기려고 시계를 민다
    r = c.post("/api/feedback", json=post_body(**kw), headers=ip(n))
    assert r.status_code == 201, r.text
    return r.json()["post"]


# ---- 글 CRUD ----
def test_create_and_list(c, clock):
    p = new_post(c, clock)
    assert p["title"] == "다크 모드"
    assert p["status"] == "received"
    assert p["likes"] == 0 and p["comment_count"] == 0
    r = c.get("/api/feedback", headers=ip())
    assert r.status_code == 200
    j = r.json()
    assert [x["id"] for x in j["posts"]] == [p["id"]]
    assert j["has_more"] is False and j["admin"] is False
    assert "pw_hash" not in r.text and "author_hash" not in r.text


def test_anonymous_nickname_default(c, clock):
    p = new_post(c, clock, nickname="")
    assert p["nickname"].startswith("익명#") and len(p["nickname"]) == 7


def test_paging_and_category_filter(c, clock):
    ids = [
        new_post(c, clock, n=i + 1, category="bug" if i % 2 else "other")["id"] for i in range(5)
    ]
    j = c.get("/api/feedback?limit=2", headers=ip()).json()
    assert [p["id"] for p in j["posts"]] == [ids[4], ids[3]] and j["has_more"] is True
    j = c.get(f"/api/feedback?limit=2&before={ids[3]}", headers=ip()).json()
    assert [p["id"] for p in j["posts"]] == [ids[2], ids[1]]
    j = c.get("/api/feedback?category=bug", headers=ip()).json()
    assert {p["id"] for p in j["posts"]} == {ids[1], ids[3]}
    assert c.get("/api/feedback?category=nope").status_code == 422
    assert c.get("/api/feedback?limit=999").status_code == 422


def test_length_limits(c, clock):
    clock.now += 61
    for kw in (
        {"title": "가" * 41},
        {"body": "가" * 501},
        {"nickname": "가" * 11},
        {"title": "   "},
        {"password": "123"},
        {"password": "12345"},
        {"password": "abcd"},
        {"category": "weird"},
    ):
        assert c.post("/api/feedback", json=post_body(**kw), headers=ip()).status_code == 422, kw
    ok = post_body(title="가" * 40, body="나" * 500, nickname="다" * 10)
    assert c.post("/api/feedback", json=ok, headers=ip()).status_code == 201


def test_filter_and_masking(c, clock):
    clock.now += 61
    r = c.post("/api/feedback", json=post_body(title="카톡 주세요"), headers=ip())
    assert r.status_code == 422 and r.json()["detail"] == "banned_title"
    r = c.post("/api/feedback", json=post_body(body="https://spam.example"), headers=ip())
    assert r.json()["detail"] == "banned_body"
    # 거절된 요청은 도배 한도를 쓰지 않는다
    p = c.post(
        "/api/feedback", json=post_body(body="테헤란로 123 앞 횡단보도가 위험해요"), headers=ip()
    )
    assert p.status_code == 201
    assert "123" not in p.json()["post"]["body"] and "***" in p.json()["post"]["body"]


def test_reserved_nickname_blocked(c, clock):
    clock.now += 61
    for nick in ("관리자", "운영자", "관 리 자", "ADMIN", "내가관리자"):
        r = c.post("/api/feedback", json=post_body(nickname=nick), headers=ip())
        assert r.status_code == 422 and r.json()["detail"] == "reserved_nickname", nick
    r = c.post("/api/feedback", json=post_body(nickname="a#b1c2"), headers=ip())
    assert r.status_code == 422 and r.json()["detail"] == "invalid_nickname"


def test_spam_limits(c, clock):
    assert c.post("/api/feedback", json=post_body(), headers=ip()).status_code == 201
    r = c.post("/api/feedback", json=post_body(), headers=ip())
    assert r.status_code == 429 and r.json()["detail"] == "rate_limited"
    assert 0 < r.json()["retry_after_seconds"] <= 60
    # 다른 접속은 영향 없음
    assert c.post("/api/feedback", json=post_body(), headers=ip(2)).status_code == 201
    # 하루 20개
    for _ in range(19):
        clock.now += 61
        assert c.post("/api/feedback", json=post_body(), headers=ip()).status_code == 201
    clock.now += 61
    r = c.post("/api/feedback", json=post_body(), headers=ip())
    assert r.status_code == 429
    clock.now += 86400
    assert c.post("/api/feedback", json=post_body(), headers=ip()).status_code == 201


def test_xss_stored_verbatim_and_json(c, clock):
    xss = '<img src=x onerror=alert(1)>"&'
    p = new_post(c, clock, title=xss[:40], body="<script>alert(1)</script>", nickname="<b>x</b>")
    r = c.get(f"/api/feedback/{p['id']}", headers=ip())
    assert r.headers["content-type"].startswith("application/json")
    j = r.json()["post"]
    assert j["title"] == xss[:40] and j["body"] == "<script>alert(1)</script>"
    assert j["nickname"] == "<b>x</b>"
    assert r.headers.get("x-content-type-options") in (None, "nosniff")


def test_control_chars_removed(c, clock):
    p = new_post(c, clock, body="안녕\x00하세‮요\n둘째 줄")
    assert p["body"] == "안녕하세요\n둘째 줄"


# ---- 수정·삭제 ----
def test_edit_with_password(c, clock):
    p = new_post(c, clock)
    url = f"/api/feedback/{p['id']}"
    edit = {"category": "bug", "title": "새 제목", "body": "새 본문", "password": "1234"}
    r = c.put(url, json={**edit, "password": "0000"}, headers=ip())
    assert r.status_code == 403 and r.json()["detail"] == "wrong_password"
    r = c.put(url, json=edit, headers=ip())
    assert r.status_code == 200
    got = r.json()["post"]
    assert (got["title"], got["category"], got["edited"]) == ("새 제목", "bug", True)


def test_edit_runs_filter(c, clock):
    p = new_post(c, clock)
    r = c.put(
        f"/api/feedback/{p['id']}",
        json={"category": "bug", "title": "카톡", "body": "x", "password": "1234"},
        headers=ip(),
    )
    assert r.status_code == 422


def test_delete_keeps_comments(c, clock):
    p = new_post(c, clock)
    clock.now += 61
    cm = c.post(
        f"/api/feedback/{p['id']}/comments",
        json={"body": "저도요", "password": "1111"},
        headers=ip(2),
    ).json()["comment"]
    assert (
        c.post(
            f"/api/feedback/{p['id']}/delete", json={"password": "9999"}, headers=ip()
        ).status_code
        == 403
    )
    assert (
        c.post(
            f"/api/feedback/{p['id']}/delete", json={"password": "1234"}, headers=ip()
        ).status_code
        == 200
    )
    j = c.get(f"/api/feedback/{p['id']}", headers=ip()).json()
    assert j["post"]["deleted"] is True
    assert j["post"]["title"] == "" and j["post"]["body"] == ""
    assert [x["id"] for x in j["comments"]] == [cm["id"]]
    # 지워진 글은 수정·재삭제·공감이 안 된다
    r = c.post(f"/api/feedback/{p['id']}/delete", json={"password": "1234"}, headers=ip())
    assert r.status_code == 404
    assert c.post(f"/api/feedback/{p['id']}/like", headers=ip()).status_code == 409


def test_wrong_password_attempt_limit_per_post_per_visitor(c, clock):
    p = new_post(c, clock)
    q = new_post(c, clock, n=2)
    url = f"/api/feedback/{p['id']}/delete"
    for _ in range(5):
        assert c.post(url, json={"password": "0000"}, headers=ip(3)).status_code == 403
    # 6번째는 맞는 번호여도 잠긴다
    r = c.post(url, json={"password": "1234"}, headers=ip(3))
    assert r.status_code == 429 and r.json()["detail"] == "too_many_attempts"
    # 다른 접속, 다른 글은 영향 없음
    assert (
        c.post(
            f"/api/feedback/{q['id']}/delete", json={"password": "0000"}, headers=ip(3)
        ).status_code
        == 403
    )
    clock.now += 3601
    assert c.post(url, json={"password": "1234"}, headers=ip(3)).status_code == 200


def test_password_not_stored_plain(tmp_path):
    import sqlite3

    app, clock = make_client(tmp_path)
    with TestClient(app) as c:
        clock.now += 61
        c.post("/api/feedback", json=post_body(password="4821"), headers=ip())
        row = (
            sqlite3.connect(tmp_path / "t.db")
            .execute("SELECT pw_hash, pw_salt, author_hash FROM feedback_posts")
            .fetchone()
        )
    assert b"4821" not in row[0] and len(row[0]) == 32 and len(row[1]) == 16
    assert "203.0.113.1" not in row[2]


# ---- 공감 ----
def test_like_toggle(c, clock):
    p = new_post(c, clock)
    url = f"/api/feedback/{p['id']}/like"
    assert c.post(url, headers=ip(2)).json() == {"liked": True, "likes": 1}
    assert c.post(url, headers=ip(3)).json() == {"liked": True, "likes": 2}
    assert c.post(url, headers=ip(2)).json() == {"liked": False, "likes": 1}
    mine = c.get("/api/feedback", headers=ip(3)).json()["posts"][0]
    other = c.get("/api/feedback", headers=ip(2)).json()["posts"][0]
    assert (mine["liked"], mine["likes"], other["liked"]) == (True, 1, False)
    assert c.post("/api/feedback/999/like", headers=ip()).status_code == 404


# ---- 댓글 ----
def test_comment_and_reply_one_level(c, clock):
    p = new_post(c, clock)
    base = f"/api/feedback/{p['id']}/comments"
    clock.now += 61
    top = c.post(base, json={"body": "동의", "password": "1111", "nickname": "나"}, headers=ip(2))
    assert top.status_code == 201
    top = top.json()["comment"]
    clock.now += 61
    reply = c.post(
        base, json={"body": "저도", "password": "1111", "parent_id": top["id"]}, headers=ip(3)
    )
    assert reply.status_code == 201 and reply.json()["comment"]["parent_id"] == top["id"]
    clock.now += 61
    deeper = c.post(
        base,
        json={"body": "더 깊게", "password": "1111", "parent_id": reply.json()["comment"]["id"]},
        headers=ip(4),
    )
    assert deeper.status_code == 422 and deeper.json()["detail"] == "invalid_parent"
    bad = c.post(base, json={"body": "x", "password": "1111", "parent_id": 999}, headers=ip(4))
    assert bad.status_code == 422
    j = c.get(f"/api/feedback/{p['id']}", headers=ip()).json()
    assert len(j["comments"]) == 2 and j["post"]["comment_count"] == 2


def test_comment_limits_and_filter(c, clock):
    p = new_post(c, clock)
    base = f"/api/feedback/{p['id']}/comments"
    clock.now += 61
    assert (
        c.post(base, json={"body": "가" * 201, "password": "1111"}, headers=ip(2)).status_code
        == 422
    )
    assert c.post(base, json={"body": "시발", "password": "1111"}, headers=ip(2)).status_code == 422
    assert (
        c.post(
            base, json={"body": "x", "password": "1111", "nickname": "관리자"}, headers=ip(2)
        ).status_code
        == 422
    )
    assert (
        c.post(base, json={"body": "가" * 200, "password": "1111"}, headers=ip(2)).status_code
        == 201
    )
    assert c.post(base, json={"body": "또", "password": "1111"}, headers=ip(2)).status_code == 429
    assert (
        c.post(
            "/api/feedback/999/comments", json={"body": "x", "password": "1111"}, headers=ip(5)
        ).status_code
        == 404
    )


def test_comment_edit_delete(c, clock):
    p = new_post(c, clock)
    clock.now += 61
    cm = c.post(
        f"/api/feedback/{p['id']}/comments",
        json={"body": "원문", "password": "5555"},
        headers=ip(2),
    ).json()["comment"]
    url = f"/api/feedback/comments/{cm['id']}"
    assert c.put(url, json={"body": "수정", "password": "0000"}, headers=ip(2)).status_code == 403
    r = c.put(url, json={"body": "수정", "password": "5555"}, headers=ip(2))
    assert r.json()["comment"]["body"] == "수정" and r.json()["comment"]["edited"] is True
    assert c.post(url + "/delete", json={"password": "5555"}, headers=ip(2)).status_code == 200
    got = c.get(f"/api/feedback/{p['id']}", headers=ip()).json()["comments"][0]
    assert got["deleted"] is True and got["body"] == ""


def test_comment_wrong_password_limit(c, clock):
    p = new_post(c, clock)
    clock.now += 61
    cm = c.post(
        f"/api/feedback/{p['id']}/comments", json={"body": "x", "password": "5555"}, headers=ip(2)
    ).json()["comment"]
    url = f"/api/feedback/comments/{cm['id']}/delete"
    for _ in range(5):
        assert c.post(url, json={"password": "0000"}, headers=ip(7)).status_code == 403
    assert c.post(url, json={"password": "5555"}, headers=ip(7)).status_code == 429


# ---- 관리자 ----
def test_admin_missing_wrong_right(c, clock):
    p = new_post(c, clock)
    url = f"/api/feedback/{p['id']}/status"
    assert c.put(url, json={"status": "done"}, headers=ip()).status_code == 403  # 헤더 없음
    bad = {**ip(), "X-Board-Key": "b" * 64}
    r = c.put(url, json={"status": "done"}, headers=bad)
    assert r.status_code == 403 and r.json()["detail"] == "invalid_admin"
    assert c.get("/api/feedback", headers=bad).status_code == 403
    assert (
        c.get(
            "/api/feedback", headers={**ip(), "X-Board-Key": "é".encode("latin-1") * 40}
        ).status_code
        == 403
    )
    r = c.put(url, json={"status": "done"}, headers=admin())
    assert r.status_code == 200
    assert c.put(url, json={"status": "weird"}, headers=admin()).status_code == 422
    assert c.get("/api/feedback", headers=admin()).json()["admin"] is True
    assert c.get("/api/feedback?status=done", headers=ip()).json()["posts"][0]["status"] == "done"
    assert c.get("/api/feedback?status=hold", headers=ip()).json()["posts"] == []


def test_admin_wrong_key_attempt_limit(c, clock):
    bad = {**ip(8), "X-Board-Key": "c" * 64}
    for _ in range(5):
        assert c.get("/api/feedback", headers=bad).status_code == 403
    r = c.get("/api/feedback", headers={**ip(8), "X-Board-Key": ADMIN})  # 맞아도 잠김
    assert r.status_code == 429 and r.json()["detail"] == "too_many_attempts"
    assert c.get("/api/feedback", headers=admin(9)).status_code == 200  # 다른 접속
    clock.now += 3601
    assert c.get("/api/feedback", headers={**ip(8), "X-Board-Key": ADMIN}).status_code == 200


@pytest.mark.parametrize("token", ["", "short-token"])
def test_admin_disabled_without_token(tmp_path, token):
    app, clock = make_client(tmp_path, token)
    with TestClient(app) as c:
        clock.now += 61
        p = c.post("/api/feedback", json=post_body(), headers=ip()).json()["post"]
        for key in (token, ADMIN, "x"):
            h = {**ip(), "X-Board-Key": key} if key else ip()
            assert (
                c.put(
                    f"/api/feedback/{p['id']}/status", json={"status": "done"}, headers=h
                ).status_code
                == 403
            )
            assert (
                c.put(
                    f"/api/feedback/{p['id']}/hidden", json={"hidden": True}, headers=h
                ).status_code
                == 403
            )
            j = c.get("/api/feedback", headers=h)
            assert j.status_code == 200 and j.json()["admin"] is False


def test_admin_badge_on_post_and_comment(c, clock):
    p = new_post(c, clock)
    clock.now += 61
    r = c.post(
        f"/api/feedback/{p['id']}/comments",
        json={"body": "반영했어요", "password": "1111"},
        headers=admin(),
    )
    assert r.json()["comment"]["is_admin"] is True
    clock.now += 61
    r = c.post("/api/feedback", json=post_body(nickname=""), headers=admin())
    assert (
        r.status_code == 201
        and r.json()["post"]["is_admin"] is True
        and r.json()["post"]["nickname"] == ""
    )
    clock.now += 61
    r = c.post("/api/feedback", json=post_body(nickname="운영자"), headers=admin())
    assert r.status_code == 201  # 관리자 자신은 막지 않는다
    # 일반 사용자의 응답에서도 배지가 보인다
    comments = c.get(f"/api/feedback/{p['id']}", headers=ip()).json()["comments"]
    assert comments[0]["is_admin"] is True


def test_admin_hide_post_and_comment(c, clock):
    p = new_post(c, clock)
    clock.now += 61
    cm = c.post(
        f"/api/feedback/{p['id']}/comments",
        json={"body": "나쁜 말", "password": "1111"},
        headers=ip(2),
    ).json()["comment"]
    h = c.put(f"/api/feedback/comments/{cm['id']}/hidden", json={"hidden": True}, headers=admin())
    assert h.status_code == 200
    shown = c.get(f"/api/feedback/{p['id']}", headers=ip()).json()
    assert shown["comments"][0]["hidden"] is True and shown["comments"][0]["body"] == ""
    seen = c.get(f"/api/feedback/{p['id']}", headers=admin()).json()
    assert seen["comments"][0]["body"] == "나쁜 말"
    assert shown["post"]["comment_count"] == 0 and seen["post"]["comment_count"] == 1

    assert (
        c.put(f"/api/feedback/{p['id']}/hidden", json={"hidden": True}, headers=admin()).status_code
        == 200
    )
    assert c.get("/api/feedback", headers=ip()).json()["posts"] == []
    assert c.get(f"/api/feedback/{p['id']}", headers=ip()).status_code == 404
    assert c.post(f"/api/feedback/{p['id']}/like", headers=ip()).status_code == 404
    assert c.get("/api/feedback", headers=admin()).json()["posts"][0]["hidden"] is True
    assert (
        c.put(
            f"/api/feedback/{p['id']}/hidden", json={"hidden": False}, headers=admin()
        ).status_code
        == 200
    )
    assert len(c.get("/api/feedback", headers=ip()).json()["posts"]) == 1
    assert (
        c.put("/api/feedback/999/hidden", json={"hidden": True}, headers=admin()).status_code == 404
    )
    assert (
        c.put(
            f"/api/feedback/comments/{cm['id']}/hidden", json={"hidden": True}, headers=ip()
        ).status_code
        == 403
    )


# ---- 비밀글 (ADR-164) ----
SECRET_TITLE = "몰래제목"
SECRET_BODY = "몰래내용"
SECRET_COMMENT = "몰래댓글"
SECRET_NICK = "몰래닉"


def new_secret(c, clock, n=1, **kw) -> dict:
    return new_post(
        c,
        clock,
        n,
        title=SECRET_TITLE,
        body=SECRET_BODY,
        nickname=SECRET_NICK,
        is_secret=True,
        **kw,
    )


def assert_clean(text: str) -> None:
    for s in (SECRET_TITLE, SECRET_BODY, SECRET_COMMENT, SECRET_NICK):
        assert s not in text


def test_secret_create_returns_full_to_author_and_flag(c, clock):
    p = new_secret(c, clock)
    assert p["is_secret"] is True and p["title"] == SECRET_TITLE and p["locked"] is False
    assert new_post(c, clock, 2)["is_secret"] is False  # 기본은 공개


def test_secret_list_and_detail_hide_body(c, clock):
    p = new_secret(c, clock)
    r = c.get("/api/feedback", headers=ip(2))
    assert_clean(r.text)
    row = r.json()["posts"][0]
    assert row["is_secret"] and row["locked"] and row["category"] == "feature"
    assert row["title"] == row["body"] == row["nickname"] == ""
    r = c.get(f"/api/feedback/{p['id']}", headers=ip(1))  # 쓴 사람 IP 라도 비밀번호 없이는 못 본다
    assert_clean(r.text)
    assert r.json()["comments"] == [] and r.json()["post"]["locked"] is True


def test_secret_unlock_success_wrong_and_limit(c, clock):
    p = new_secret(c, clock)
    pid = p["id"]
    r = c.post(f"/api/feedback/{pid}/unlock", json={"password": "1234"}, headers=ip(5))
    assert r.status_code == 200
    assert r.json()["post"]["body"] == SECRET_BODY and r.json()["post"]["locked"] is False
    for _ in range(5):
        r = c.post(f"/api/feedback/{pid}/unlock", json={"password": "0000"}, headers=ip(6))
        assert r.status_code == 403 and r.json()["detail"] == "wrong_password"
        assert_clean(r.text)
    r = c.post(f"/api/feedback/{pid}/unlock", json={"password": "1234"}, headers=ip(6))
    assert r.status_code == 429  # 맞아도 잠김
    assert_clean(r.text)
    assert (
        c.post("/api/feedback/999/unlock", json={"password": "1234"}, headers=ip(7)).status_code
        == 404
    )
    assert (
        c.post(f"/api/feedback/{pid}/unlock", json={"password": "12"}, headers=ip(7)).status_code
        == 422
    )


def test_secret_admin_sees_all(c, clock):
    p = new_secret(c, clock)
    pid = p["id"]
    r = c.get("/api/feedback", headers=admin())
    assert r.json()["posts"][0]["body"] == SECRET_BODY
    r = c.get(f"/api/feedback/{pid}", headers=admin())
    assert r.json()["post"]["title"] == SECRET_TITLE
    r = c.post(f"/api/feedback/{pid}/unlock", json={"password": "0000"}, headers=admin())
    assert r.status_code == 200 and r.json()["post"]["body"] == SECRET_BODY


def test_secret_comments_permissions(c, clock):
    pid = new_secret(c, clock)["id"]
    url = f"/api/feedback/{pid}/comments"
    base = {"body": SECRET_COMMENT, "password": "5555"}
    # 비밀번호 없이/틀리게: 거절
    r = c.post(url, json=base, headers=ip(2))
    assert r.status_code == 403 and r.json()["detail"] == "secret_locked"
    r = c.post(url, json={**base, "post_password": "0000"}, headers=ip(2))
    assert r.status_code == 403 and r.json()["detail"] == "wrong_password"
    # 쓴 사람(글 비밀번호) 허용
    clock.now += 61
    r = c.post(url, json={**base, "post_password": "1234"}, headers=ip(3))
    assert r.status_code == 201
    # 관리자 허용
    clock.now += 61
    r = c.post(url, json={"body": "관리자답", "password": "7777"}, headers=admin())
    assert r.status_code == 201 and r.json()["comment"]["is_admin"] is True
    # 읽기: 일반인은 댓글·수·본문 모두 없음
    for path in ("", f"/{pid}"):
        t = c.get(f"/api/feedback{path}", headers=ip(2)).text
        assert_clean(t) and "관리자답" not in t
    assert c.get("/api/feedback", headers=ip(2)).json()["posts"][0]["comment_count"] == 0
    # 열면 댓글도 온다
    j = c.post(f"/api/feedback/{pid}/unlock", json={"password": "1234"}, headers=ip(3)).json()
    assert [x["body"] for x in j["comments"]] == [SECRET_COMMENT, "관리자답"]
    assert j["post"]["comment_count"] == 2


def test_secret_like_rejected_even_for_admin(c, clock):
    pid = new_secret(c, clock)["id"]
    for h in (ip(2), admin()):
        r = c.post(f"/api/feedback/{pid}/like", headers=h)
        assert r.status_code == 403 and r.json()["detail"] == "secret_no_like"


def test_secret_edit_and_delete_by_password(c, clock):
    pid = new_secret(c, clock)["id"]
    r = c.put(
        f"/api/feedback/{pid}",
        json={"category": "bug", "title": "수정제목", "body": "수정내용", "password": "1234"},
        headers=ip(4),
    )
    assert r.status_code == 200 and r.json()["post"]["title"] == "수정제목"
    assert c.get(f"/api/feedback/{pid}", headers=ip(2)).json()["post"]["title"] == ""
    assert "수정" not in c.get("/api/feedback", headers=ip(2)).text
    assert (
        c.post(f"/api/feedback/{pid}/delete", json={"password": "1234"}, headers=ip(4)).status_code
        == 200
    )
    assert (
        c.post(f"/api/feedback/{pid}/unlock", json={"password": "1234"}, headers=ip(4)).status_code
        == 404
    )


def test_public_post_unchanged_and_hidden_secret_404(c, clock):
    p = new_post(c, clock)
    assert p["is_secret"] is False and p["locked"] is False
    r = c.get("/api/feedback", headers=ip(2)).json()["posts"][0]
    assert r["title"] == "다크 모드" and r["is_secret"] is False
    assert c.post(f"/api/feedback/{p['id']}/like", headers=ip(2)).json()["liked"] is True
    s = new_secret(c, clock)["id"]
    assert (
        c.put(f"/api/feedback/{s}/hidden", json={"hidden": True}, headers=admin()).status_code
        == 200
    )
    r = c.post(f"/api/feedback/{s}/unlock", json={"password": "1234"}, headers=ip(3))
    assert r.status_code == 404


def test_secret_column_migration(tmp_path):
    import sqlite3

    from app.store.feedback_repo import FeedbackRepo

    path = tmp_path / "old.db"
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE feedback_posts (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL,"
        " title TEXT NOT NULL, body TEXT NOT NULL, nickname TEXT NOT NULL,"
        " is_admin INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'received',"
        " hidden INTEGER NOT NULL DEFAULT 0, deleted INTEGER NOT NULL DEFAULT 0,"
        " pw_salt BLOB NOT NULL, pw_hash BLOB NOT NULL, author_hash TEXT NOT NULL,"
        " created_at INTEGER NOT NULL, updated_at INTEGER)"
    )
    db.execute(
        "INSERT INTO feedback_posts (category,title,body,nickname,pw_salt,pw_hash,author_hash,"
        "created_at) VALUES ('bug','옛글','내용','닉',x'00',x'00','h',1)"
    )
    db.commit()
    db.close()
    for _ in range(2):  # 두 번 열어도 안전
        repo = FeedbackRepo(path)
        cols = {r[1] for r in repo._conn.execute("PRAGMA table_info(feedback_posts)")}
        assert "is_secret" in cols
        assert repo._conn.execute("SELECT is_secret FROM feedback_posts").fetchone()[0] == 0
        repo.close()

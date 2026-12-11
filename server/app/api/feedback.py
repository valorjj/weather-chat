"""건의함 API (docs/11-feedback-board.md, ADR-121).

경로는 `/api/feedback`. (`/api/board` 는 광장 현황판이 이미 쓴다.)
- 접속 구분: IP 원본은 저장하지 않고 서버 비밀값으로 만든 해시(HMAC)만 쓴다.
  Cloudflare Tunnel 뒤라 `CF-Connecting-IP` 가 있으면 그 값, 없으면 소켓 주소를 쓴다.
- 비밀번호(숫자 4자리)는 솔트+서버 후추를 넣은 PBKDF2 해시로만 저장한다.
- 관리자: 헤더 `X-Board-Key` 를 `hmac.compare_digest` 로 비교한다. 토큰이 없으면 기능이 모두 꺼진다.
- 모든 응답은 JSON 이다. 문자열은 HTML 이스케이프 없이 저장하고, 화면은 textContent 로만 그린다.
"""

import asyncio
import hashlib
import hmac
import logging
import re
import secrets
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, StringConstraints

from app.config import Settings
from app.harness.preprocess import mask_pii
from app.moderation.filter import is_allowed
from app.nickname import NICK_MAX

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/feedback")

TITLE_MAX = 40
BODY_MAX = 500
COMMENT_MAX = 200
PAGE_MAX = 50
MIN_TOKEN_LEN = 32
ADMIN_HEADER = "x-board-key"

WRITE_RULES = ((60, 1), (86400, 20))  # (초, 최대 횟수): 1분 1개, 하루 20개
ATTEMPT_RULES = ((3600, 5),)  # 틀린 비밀번호·관리자 키: 시간당 5회

Category = Literal["feature", "inconvenience", "bug", "design", "other"]
Status = Literal["received", "reviewing", "done", "hold"]

_Str = StringConstraints(strip_whitespace=True)
_Password = Annotated[str, StringConstraints(pattern=r"^\d{4}$")]
_CONTROL = re.compile(r"[\x00-\x09\x0b-\x1f\x7f​-‏‪-‮⁦-⁩﻿]")
_NICK_STRIP = re.compile(r"[^0-9a-z가-힣]")
_RESERVED_NICK = ("관리자", "운영자", "운영진", "admin")


class PostIn(BaseModel):
    category: Category
    title: Annotated[str, _Str, StringConstraints(min_length=1, max_length=TITLE_MAX)]
    body: Annotated[str, _Str, StringConstraints(min_length=1, max_length=BODY_MAX)]
    nickname: Annotated[str, _Str, StringConstraints(max_length=NICK_MAX)] = ""
    password: _Password
    is_secret: bool = False


class PostEdit(BaseModel):
    category: Category
    title: Annotated[str, _Str, StringConstraints(min_length=1, max_length=TITLE_MAX)]
    body: Annotated[str, _Str, StringConstraints(min_length=1, max_length=BODY_MAX)]
    password: _Password


class CommentIn(BaseModel):
    body: Annotated[str, _Str, StringConstraints(min_length=1, max_length=COMMENT_MAX)]
    nickname: Annotated[str, _Str, StringConstraints(max_length=NICK_MAX)] = ""
    password: _Password
    parent_id: int | None = None
    post_password: _Password | None = None  # 비밀글에 댓글을 달 때 글 비밀번호(관리자는 생략)


class CommentEdit(BaseModel):
    body: Annotated[str, _Str, StringConstraints(min_length=1, max_length=COMMENT_MAX)]
    password: _Password


class PasswordIn(BaseModel):
    password: _Password


class StatusIn(BaseModel):
    status: Status


class HiddenIn(BaseModel):
    hidden: bool


class _Windows:
    """키별 시각 목록으로 만든 슬라이딩 윈도 제한(프로세스 메모리, 재시작하면 초기화)."""

    def __init__(self) -> None:
        self._hits: dict[str, list[int]] = {}

    def retry_after(self, key: str, now: int, rules: tuple[tuple[int, int], ...]) -> int:
        """제한에 걸리면 풀릴 때까지 남은 초, 아니면 0."""
        hits = self._hits.get(key, [])
        wait = 0
        for window, limit in rules:
            recent = [t for t in hits if t > now - window]
            if len(recent) >= limit:
                wait = max(wait, recent[-limit] + window - now)
        return wait

    def record(self, key: str, now: int) -> None:
        if len(self._hits) > 5000:  # 메모리 상한: 하루 넘은 키는 버린다
            self._hits = {k: v for k, v in self._hits.items() if v and v[-1] > now - 86400}
        hits = [t for t in self._hits.get(key, []) if t > now - 86400]
        hits.append(now)
        self._hits[key] = hits


class FeedbackGuard:
    """접속 해시·비밀번호 해시·관리자 확인·제한을 한곳에 모은다."""

    def __init__(self, settings: Settings, secret: bytes) -> None:
        self._salt = hashlib.sha256(b"feedback-v1:" + secret).digest()
        token = settings.BOARD_ADMIN_TOKEN.get_secret_value().strip()
        self._token = token.encode() if len(token) >= MIN_TOKEN_LEN else b""
        if token and not self._token:
            logger.warning("BOARD_ADMIN_TOKEN 이 %d자 미만이라 관리자 기능을 끕니다", MIN_TOKEN_LEN)
        self.writes = _Windows()
        self.attempts = _Windows()

    def who(self, request: Request) -> str:
        ip = request.headers.get("cf-connecting-ip") or (
            request.client.host if request.client else ""
        )
        return hmac.new(self._salt, ip.strip().encode(), hashlib.sha256).hexdigest()[:16]

    def hash_password(self, password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt + self._salt, 50_000)

    async def new_secret(self, password: str) -> dict[str, bytes]:
        salt = secrets.token_bytes(16)
        digest = await asyncio.to_thread(self.hash_password, password, salt)
        return {"pw_salt": salt, "pw_hash": digest}

    def is_admin(self, request: Request, now: int) -> bool:
        """헤더 없음 False. 틀리면 403, 틀린 시도가 많으면 429. 토큰이 꺼져 있으면 헤더를 무시."""
        given = request.headers.get(ADMIN_HEADER)
        if not given or not self._token:
            return False
        key = f"admin:{self.who(request)}"
        _raise_if_locked(self.attempts, key, now)
        if hmac.compare_digest(given.strip().encode(), self._token):
            return True
        self.attempts.record(key, now)
        raise HTTPException(status_code=403, detail="invalid_admin")

    def require_admin(self, request: Request, now: int) -> None:
        if not self.is_admin(request, now):
            raise HTTPException(status_code=403, detail="admin_only")

    def check_write(self, request: Request, kind: str, now: int) -> str:
        key = f"{kind}:{self.who(request)}"
        wait = self.writes.retry_after(key, now, WRITE_RULES)
        if wait:
            raise _TooMany("rate_limited", wait)
        self.writes.record(key, now)
        return self.who(request)

    async def verify_password(
        self, request: Request, repo, kind: str, item_id: int, password: str, now: int
    ) -> None:
        """맞으면 통과. 글·댓글마다 접속당 틀린 시도를 시간당 5회로 제한한다."""
        key = f"pw:{kind}{item_id}:{self.who(request)}"
        _raise_if_locked(self.attempts, key, now)
        secret = await repo.secret_of(kind, item_id)
        if secret is None:
            raise HTTPException(status_code=404, detail="not_found")
        salt, expected = secret
        digest = await asyncio.to_thread(self.hash_password, password, salt)
        if not hmac.compare_digest(digest, expected):
            self.attempts.record(key, now)
            raise HTTPException(status_code=403, detail="wrong_password")


class _TooMany(Exception):
    def __init__(self, detail: str, retry_after: int) -> None:
        self.detail, self.retry_after = detail, retry_after


def _raise_if_locked(windows: _Windows, key: str, now: int) -> None:
    wait = windows.retry_after(key, now, ATTEMPT_RULES)
    if wait:
        raise _TooMany("too_many_attempts", wait)


def _too_many_response(exc: _TooMany) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": exc.detail, "retry_after_seconds": exc.retry_after},
        headers={"Retry-After": str(exc.retry_after)},
    )


def _clean(text: str) -> str:
    """제어 문자·방향 조작 문자를 지우고 줄바꿈은 \\n 으로 통일한다."""
    return _CONTROL.sub("", text.replace("\r\n", "\n").replace("\r", "\n")).strip()


def _checked_text(value: str, field: str) -> str:
    """금칙어·연락처는 거절(422), 전화번호·상세 주소는 마스킹해서 저장한다."""
    text = _clean(value)
    if not text:
        raise HTTPException(status_code=422, detail=f"empty_{field}")
    if not is_allowed(text):
        raise HTTPException(status_code=422, detail=f"banned_{field}")
    return mask_pii(text)


def _nickname(raw: str, who: str, admin: bool) -> str:
    nick = _clean(raw)
    if not nick:
        return "" if admin else f"익명#{who[:4]}"
    if "#" in nick:
        raise HTTPException(status_code=422, detail="invalid_nickname")
    if not admin and any(w in _NICK_STRIP.sub("", nick.lower()) for w in _RESERVED_NICK):
        raise HTTPException(status_code=422, detail="reserved_nickname")
    return _checked_text(nick, "nickname")


def _post_out(r: dict[str, Any], show: bool = False) -> dict[str, Any]:
    """비밀글은 show(관리자·비밀번호를 낸 쓴 사람)일 때만 본문을 싣는다. 아니면 자리만 남긴다."""
    locked = bool(r["is_secret"]) and not show
    return {
        "id": r["id"],
        "category": r["category"],
        "title": "" if locked else r["title"],
        "body": "" if locked else r["body"],
        "nickname": "" if locked else r["nickname"],
        "is_admin": bool(r["is_admin"]) and not locked,
        "status": r["status"],
        "hidden": bool(r["hidden"]),
        "deleted": bool(r["deleted"]),
        "edited": bool(r["updated_at"]) and not r["deleted"] and not locked,
        "created_at": r["created_at"],
        "likes": 0 if r["is_secret"] else r["likes"],
        "liked": False if r["is_secret"] else bool(r["liked"]),
        "comment_count": 0 if locked else r["comment_count"],
        "is_secret": bool(r["is_secret"]),
        "locked": locked,
    }


def _comment_out(r: dict[str, Any], admin: bool) -> dict[str, Any]:
    masked = bool(r["hidden"]) and not admin  # 숨긴 댓글은 자리만 남겨 대댓글 구조를 지킨다
    return {
        "id": r["id"],
        "post_id": r["post_id"],
        "parent_id": r["parent_id"],
        "body": "" if masked else r["body"],
        "nickname": "" if masked else r["nickname"],
        "is_admin": bool(r["is_admin"]) and not masked,
        "hidden": bool(r["hidden"]),
        "deleted": bool(r["deleted"]),
        "edited": bool(r["updated_at"]) and not r["deleted"],
        "created_at": r["created_at"],
    }


def _ctx(request: Request):
    s = request.app.state
    return s.feedback, s.feedback_repo, s.clock()


async def _visible_post(repo, post_id: int, who: str, admin: bool) -> dict[str, Any]:
    row = await repo.get_post(post_id, who=who, admin=admin)
    if row is None or (row["hidden"] and not admin):
        raise HTTPException(status_code=404, detail="not_found")
    return row


@router.get("")
async def list_posts(
    request: Request,
    before: int | None = Query(None, ge=1),
    limit: int = Query(20, ge=1, le=PAGE_MAX),
    category: Category | None = None,
    status: Status | None = None,
):
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
    except _TooMany as e:
        return _too_many_response(e)
    rows = await repo.list_posts(
        who=guard.who(request),
        admin=admin,
        before=before,
        limit=limit + 1,
        category=category,
        status=status,
    )
    return {
        "posts": [_post_out(r, admin) for r in rows[:limit]],
        "has_more": len(rows) > limit,
        "admin": admin,
    }


@router.get("/{post_id}")
async def get_post(request: Request, post_id: int):
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
        post = await _visible_post(repo, post_id, guard.who(request), admin)
    except _TooMany as e:
        return _too_many_response(e)
    if post["is_secret"] and not admin:  # 비밀글: 권한 없으면 댓글도 싣지 않는다
        return {"post": _post_out(post), "comments": [], "admin": admin}
    comments = await repo.list_comments(post_id)
    return {
        "post": _post_out(post, admin),
        "comments": [_comment_out(c, admin) for c in comments],
        "admin": admin,
    }


@router.post("/{post_id}/unlock")
async def unlock_post(post_id: int, body: PasswordIn, request: Request):
    """쓴 사람이 글 비밀번호로 비밀글(본문+댓글)을 연다. 비밀번호는 본문으로만 받는다."""
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
        who = guard.who(request)
        post = await _visible_post(repo, post_id, who, admin)
        if not admin:
            await guard.verify_password(request, repo, "post", post_id, body.password, now)
    except _TooMany as e:
        return _too_many_response(e)
    comments = await repo.list_comments(post_id)
    return {
        "post": _post_out(post, True),
        "comments": [_comment_out(c, admin) for c in comments],
        "admin": admin,
    }


@router.post("", status_code=201)
async def create_post(body: PostIn, request: Request):
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
        who = guard.who(request)
        nickname = _nickname(body.nickname, who, admin)
        title = _checked_text(body.title, "title")
        text = _checked_text(body.body, "body")
        guard.check_write(request, "post", now)
        secret = await guard.new_secret(body.password)
    except _TooMany as e:
        return _too_many_response(e)
    post_id = await repo.insert_post(
        category=body.category,
        title=title,
        body=text,
        nickname=nickname,
        is_admin=int(admin),
        author_hash=who,
        created_at=now,
        is_secret=int(body.is_secret),
        **secret,
    )
    row = await repo.get_post(post_id, who=who, admin=admin)
    return JSONResponse(status_code=201, content={"post": _post_out(row, True)})


@router.put("/{post_id}")
async def edit_post(post_id: int, body: PostEdit, request: Request):
    guard, repo, now = _ctx(request)
    title = _checked_text(body.title, "title")
    text = _checked_text(body.body, "body")
    try:
        await guard.verify_password(request, repo, "post", post_id, body.password, now)
    except _TooMany as e:
        return _too_many_response(e)
    await repo.update_post(post_id, body.category, title, text, now)
    row = await repo.get_post(post_id, who=guard.who(request), admin=False)
    return {"post": _post_out(row, True)}


@router.post("/{post_id}/delete")
async def delete_post(post_id: int, body: PasswordIn, request: Request):
    guard, repo, now = _ctx(request)
    try:
        await guard.verify_password(request, repo, "post", post_id, body.password, now)
    except _TooMany as e:
        return _too_many_response(e)
    await repo.soft_delete("post", post_id, now)
    return {"ok": True}


@router.post("/{post_id}/like")
async def like_post(post_id: int, request: Request):
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
        who = guard.who(request)
        post = await _visible_post(repo, post_id, who, admin)
    except _TooMany as e:
        return _too_many_response(e)
    if post["is_secret"]:
        raise HTTPException(status_code=403, detail="secret_no_like")
    if post["deleted"]:
        raise HTTPException(status_code=409, detail="deleted")
    liked, likes = await repo.toggle_like(post_id, who)
    return {"liked": liked, "likes": likes}


@router.put("/{post_id}/status")
async def set_status(post_id: int, body: StatusIn, request: Request):
    guard, repo, now = _ctx(request)
    try:
        guard.require_admin(request, now)
    except _TooMany as e:
        return _too_many_response(e)
    if not await repo.set_status(post_id, body.status):
        raise HTTPException(status_code=404, detail="not_found")
    return {"status": body.status}


@router.put("/{post_id}/hidden")
async def hide_post(post_id: int, body: HiddenIn, request: Request):
    return await _hide(request, "post", post_id, body.hidden)


@router.put("/comments/{comment_id}/hidden")
async def hide_comment(comment_id: int, body: HiddenIn, request: Request):
    return await _hide(request, "comment", comment_id, body.hidden)


async def _hide(request: Request, kind: str, item_id: int, hidden: bool):
    guard, repo, now = _ctx(request)
    try:
        guard.require_admin(request, now)
    except _TooMany as e:
        return _too_many_response(e)
    if not await repo.set_hidden(kind, item_id, hidden):
        raise HTTPException(status_code=404, detail="not_found")
    return {"hidden": hidden}


@router.post("/{post_id}/comments", status_code=201)
async def create_comment(post_id: int, body: CommentIn, request: Request):
    guard, repo, now = _ctx(request)
    try:
        admin = guard.is_admin(request, now)
        who = guard.who(request)
        post = await _visible_post(repo, post_id, who, admin)
        if post["is_secret"] and not admin:  # 비밀글 댓글: 글 비밀번호를 낸 쓴 사람만
            if body.post_password is None:
                raise HTTPException(status_code=403, detail="secret_locked")
            await guard.verify_password(request, repo, "post", post_id, body.post_password, now)
        if body.parent_id is not None:
            parent = await repo.get_comment(body.parent_id)
            # 대댓글은 1단계까지: 같은 글의 최상위 댓글에만 달 수 있다
            if (
                parent is None
                or parent["post_id"] != post_id
                or parent["parent_id"] is not None
                or (parent["hidden"] and not admin)
            ):
                raise HTTPException(status_code=422, detail="invalid_parent")
        nickname = _nickname(body.nickname, who, admin)
        text = _checked_text(body.body, "body")
        guard.check_write(request, "comment", now)
        secret = await guard.new_secret(body.password)
    except _TooMany as e:
        return _too_many_response(e)
    comment_id = await repo.insert_comment(
        post_id=post_id,
        parent_id=body.parent_id,
        body=text,
        nickname=nickname,
        is_admin=int(admin),
        author_hash=who,
        created_at=now,
        **secret,
    )
    row = await repo.get_comment(comment_id)
    return JSONResponse(status_code=201, content={"comment": _comment_out(row, admin)})


@router.put("/comments/{comment_id}")
async def edit_comment(comment_id: int, body: CommentEdit, request: Request):
    guard, repo, now = _ctx(request)
    text = _checked_text(body.body, "body")
    try:
        await guard.verify_password(request, repo, "comment", comment_id, body.password, now)
    except _TooMany as e:
        return _too_many_response(e)
    await repo.update_comment(comment_id, text, now)
    return {"comment": _comment_out(await repo.get_comment(comment_id), False)}


@router.post("/comments/{comment_id}/delete")
async def delete_comment(comment_id: int, body: PasswordIn, request: Request):
    guard, repo, now = _ctx(request)
    try:
        await guard.verify_password(request, repo, "comment", comment_id, body.password, now)
    except _TooMany as e:
        return _too_many_response(e)
    await repo.soft_delete("comment", comment_id, now)
    return {"ok": True}

"""건의함 SQLite 저장소 (docs/11-feedback-board.md, ADR-121).

제보 DB 파일을 같이 쓰되 연결은 따로 연다. 비밀번호는 솔트 해시로만, 접속은 해시값으로만 저장한다.
이 저장소는 해시 열을 밖으로 돌려주지 않는다(`_PUBLIC_*` 열만 선택). 해시 비교용 조회는 `secret_of`.
"""

import asyncio
import sqlite3
from pathlib import Path
from typing import Any

_SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    nickname TEXT NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'received',
    hidden INTEGER NOT NULL DEFAULT 0,
    deleted INTEGER NOT NULL DEFAULT 0,
    pw_salt BLOB NOT NULL,
    pw_hash BLOB NOT NULL,
    author_hash TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    updated_at INTEGER,
    is_secret INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_fb_posts_cat ON feedback_posts(category, id);
CREATE TABLE IF NOT EXISTS feedback_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    parent_id INTEGER,
    body TEXT NOT NULL,
    nickname TEXT NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0,
    hidden INTEGER NOT NULL DEFAULT 0,
    deleted INTEGER NOT NULL DEFAULT 0,
    pw_salt BLOB NOT NULL,
    pw_hash BLOB NOT NULL,
    author_hash TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    updated_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_fb_comments_post ON feedback_comments(post_id, id);
CREATE TABLE IF NOT EXISTS feedback_likes (
    post_id INTEGER NOT NULL,
    voter_hash TEXT NOT NULL,
    PRIMARY KEY (post_id, voter_hash)
);
"""

_POST_COLS = (
    "p.id, p.category, p.title, p.body, p.nickname, p.is_admin, p.status, p.hidden, p.deleted,"
    " p.created_at, p.updated_at, p.is_secret"
)
_POST_SELECT = (
    f"SELECT {_POST_COLS},"
    " (SELECT COUNT(*) FROM feedback_likes l WHERE l.post_id = p.id) AS likes,"
    " EXISTS(SELECT 1 FROM feedback_likes l WHERE l.post_id = p.id AND l.voter_hash = :who)"
    "   AS liked,"
    " (SELECT COUNT(*) FROM feedback_comments c WHERE c.post_id = p.id"
    "   AND (:admin = 1 OR c.hidden = 0)) AS comment_count"
    " FROM feedback_posts p"
)
_COMMENT_COLS = (
    "id, post_id, parent_id, body, nickname, is_admin, hidden, deleted, created_at, updated_at"
)

_TABLES = {"post": "feedback_posts", "comment": "feedback_comments"}


class FeedbackRepo:
    def __init__(self, path: Path | str):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = asyncio.Lock()
        self._conn.executescript(_SCHEMA)
        self._migrate()
        self._conn.commit()

    def _migrate(self) -> None:
        """옛 DB 파일에 is_secret 열(기본 0=공개)을 더한다. 여러 번 실행해도 안전."""
        have = {r["name"] for r in self._conn.execute("PRAGMA table_info(feedback_posts)")}
        if "is_secret" not in have:
            self._conn.execute(
                "ALTER TABLE feedback_posts ADD COLUMN is_secret INTEGER NOT NULL DEFAULT 0"
            )

    def close(self) -> None:
        self._conn.close()

    async def _run(self, fn):
        async with self._lock:
            return await asyncio.to_thread(fn)

    @staticmethod
    def _table(kind: str) -> str:
        return _TABLES[kind]  # kind 는 서버 코드가 고르는 상수만(사용자 입력 아님)

    # ---- 글 ----
    async def insert_post(self, **v: Any) -> int:
        def _do() -> int:
            cur = self._conn.execute(
                "INSERT INTO feedback_posts (category, title, body, nickname, is_admin,"
                " pw_salt, pw_hash, author_hash, created_at, is_secret)"
                " VALUES (:category, :title, :body, :nickname, :is_admin,"
                " :pw_salt, :pw_hash, :author_hash, :created_at, :is_secret)",
                v,
            )
            self._conn.commit()
            return int(cur.lastrowid)

        return await self._run(_do)

    async def list_posts(
        self,
        *,
        who: str,
        admin: bool,
        before: int | None,
        limit: int,
        category: str | None,
        status: str | None,
    ) -> list[dict[str, Any]]:
        where, args = ["1=1"], {"who": who, "admin": int(admin), "limit": limit}
        if not admin:
            where.append("p.hidden = 0")
        if before is not None:
            where.append("p.id < :before")
            args["before"] = before
        if category:
            where.append("p.category = :category")
            args["category"] = category
        if status:
            where.append("p.status = :status")
            args["status"] = status

        def _do() -> list[dict[str, Any]]:
            rows = self._conn.execute(
                f"{_POST_SELECT} WHERE {' AND '.join(where)} ORDER BY p.id DESC LIMIT :limit",
                args,
            ).fetchall()
            return [dict(r) for r in rows]

        return await self._run(_do)

    async def get_post(self, post_id: int, *, who: str, admin: bool) -> dict[str, Any] | None:
        def _do() -> dict[str, Any] | None:
            r = self._conn.execute(
                f"{_POST_SELECT} WHERE p.id = :id",
                {"id": post_id, "who": who, "admin": int(admin)},
            ).fetchone()
            return dict(r) if r else None

        return await self._run(_do)

    # ---- 댓글 ----
    async def insert_comment(self, **v: Any) -> int:
        def _do() -> int:
            cur = self._conn.execute(
                "INSERT INTO feedback_comments (post_id, parent_id, body, nickname, is_admin,"
                " pw_salt, pw_hash, author_hash, created_at)"
                " VALUES (:post_id, :parent_id, :body, :nickname, :is_admin,"
                " :pw_salt, :pw_hash, :author_hash, :created_at)",
                v,
            )
            self._conn.commit()
            return int(cur.lastrowid)

        return await self._run(_do)

    async def list_comments(self, post_id: int) -> list[dict[str, Any]]:
        def _do() -> list[dict[str, Any]]:
            rows = self._conn.execute(
                f"SELECT {_COMMENT_COLS} FROM feedback_comments WHERE post_id = ? ORDER BY id",
                (post_id,),
            ).fetchall()
            return [dict(r) for r in rows]

        return await self._run(_do)

    async def get_comment(self, comment_id: int) -> dict[str, Any] | None:
        def _do() -> dict[str, Any] | None:
            r = self._conn.execute(
                f"SELECT {_COMMENT_COLS} FROM feedback_comments WHERE id = ?", (comment_id,)
            ).fetchone()
            return dict(r) if r else None

        return await self._run(_do)

    # ---- 공통(글·댓글) ----
    async def secret_of(self, kind: str, item_id: int) -> tuple[bytes, bytes] | None:
        """(솔트, 비밀번호 해시). 지워진 글·댓글은 None 이라 수정·삭제가 안 된다."""
        t = self._table(kind)

        def _do():
            r = self._conn.execute(
                f"SELECT pw_salt, pw_hash FROM {t} WHERE id = ? AND deleted = 0", (item_id,)
            ).fetchone()
            return (bytes(r["pw_salt"]), bytes(r["pw_hash"])) if r else None

        return await self._run(_do)

    async def update_post(self, post_id: int, category: str, title: str, body: str, now: int):
        def _do() -> None:
            self._conn.execute(
                "UPDATE feedback_posts SET category=?, title=?, body=?, updated_at=? WHERE id=?",
                (category, title, body, now, post_id),
            )
            self._conn.commit()

        await self._run(_do)

    async def update_comment(self, comment_id: int, body: str, now: int) -> None:
        def _do() -> None:
            self._conn.execute(
                "UPDATE feedback_comments SET body=?, updated_at=? WHERE id=?",
                (body, now, comment_id),
            )
            self._conn.commit()

        await self._run(_do)

    async def soft_delete(self, kind: str, item_id: int, now: int) -> None:
        """'삭제된 글입니다'로 바꾼다. 내용은 비우고 행과 댓글은 남긴다."""
        t = self._table(kind)
        cols = "title = '', body = ''" if kind == "post" else "body = ''"

        def _do() -> None:
            self._conn.execute(
                f"UPDATE {t} SET deleted = 1, {cols}, nickname = '', updated_at = ? WHERE id = ?",
                (now, item_id),
            )
            self._conn.commit()

        await self._run(_do)

    async def set_hidden(self, kind: str, item_id: int, hidden: bool) -> bool:
        t = self._table(kind)

        def _do() -> bool:
            cur = self._conn.execute(
                f"UPDATE {t} SET hidden = ? WHERE id = ?", (int(hidden), item_id)
            )
            self._conn.commit()
            return cur.rowcount > 0

        return await self._run(_do)

    async def set_status(self, post_id: int, status: str) -> bool:
        def _do() -> bool:
            cur = self._conn.execute(
                "UPDATE feedback_posts SET status = ? WHERE id = ?", (status, post_id)
            )
            self._conn.commit()
            return cur.rowcount > 0

        return await self._run(_do)

    async def toggle_like(self, post_id: int, voter: str) -> tuple[bool, int]:
        """누르면 공감, 다시 누르면 취소. (지금 눌린 상태, 공감 수)"""

        def _do() -> tuple[bool, int]:
            cur = self._conn.execute(
                "DELETE FROM feedback_likes WHERE post_id = ? AND voter_hash = ?",
                (post_id, voter),
            )
            liked = cur.rowcount == 0
            if liked:
                self._conn.execute(
                    "INSERT INTO feedback_likes (post_id, voter_hash) VALUES (?, ?)",
                    (post_id, voter),
                )
            self._conn.commit()
            n = self._conn.execute(
                "SELECT COUNT(*) FROM feedback_likes WHERE post_id = ?", (post_id,)
            ).fetchone()[0]
            return liked, int(n)

        return await self._run(_do)

"""쪽지 SQLite 저장소 (ADR-168). 쓴 사람·공감·신고하는 사람은 해시로만 저장한다(IP 원본 없음).

제보 DB 파일을 같이 쓰되 연결은 따로 연다(CollectionRepo 와 같은 방식).
만료·숨김은 조회 때 거르고(`expires_at > now AND hidden = 0`), 주기 정리가 행을 지운다.
"""

import asyncio
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from app.trinkets import KST

_SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    place_id TEXT NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    text TEXT NOT NULL,
    author_hash TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    likes INTEGER NOT NULL DEFAULT 0,
    likes_seen INTEGER NOT NULL DEFAULT 0,
    hidden INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_notes_place ON notes(place_id, hidden, expires_at);
CREATE INDEX IF NOT EXISTS idx_notes_author ON notes(author_hash);
CREATE TABLE IF NOT EXISTS note_likes (
    note_id INTEGER NOT NULL,
    who_hash TEXT NOT NULL,
    PRIMARY KEY (note_id, who_hash)
);
CREATE TABLE IF NOT EXISTS note_reports (
    note_id INTEGER NOT NULL,
    who_hash TEXT NOT NULL,
    ip_hash TEXT NOT NULL,
    PRIMARY KEY (note_id, who_hash)
);
CREATE TABLE IF NOT EXISTS note_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    who_hash TEXT NOT NULL,
    ip_hash TEXT NOT NULL,
    day TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_note_posts_who ON note_posts(who_hash, day);
CREATE INDEX IF NOT EXISTS idx_note_posts_ip ON note_posts(ip_hash, day);
CREATE TABLE IF NOT EXISTS note_actions (
    who_hash TEXT NOT NULL,
    day TEXT NOT NULL,
    kind TEXT NOT NULL,
    n INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (who_hash, day, kind)
);
"""

POST_KEEP_DAYS = 3


class NotesRepo:
    def __init__(self, path: Path | str):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = asyncio.Lock()
        self._conn.executescript(_SCHEMA)  # 모두 IF NOT EXISTS: 옛 운영 DB 에 추가형으로 붙는다
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    async def _run(self, fn):
        """한 번에 하나(락): 한도 확인과 기록이 한 덩어리로 실행된다. 예외면 되돌린다."""
        async with self._lock:

            def _guard():
                try:
                    return fn()
                except BaseException:
                    self._conn.rollback()
                    raise

            return await asyncio.to_thread(_guard)

    # ---- 내부 ----
    def _live(self, note_id: int, now: int) -> sqlite3.Row | None:
        return self._conn.execute(
            "SELECT * FROM notes WHERE id = ? AND hidden = 0 AND expires_at > ?", (note_id, now)
        ).fetchone()

    def _delete(self, ids: list[int]) -> None:
        for i in ids:
            self._conn.execute("DELETE FROM note_likes WHERE note_id = ?", (i,))
            self._conn.execute("DELETE FROM note_reports WHERE note_id = ?", (i,))
            self._conn.execute("DELETE FROM notes WHERE id = ?", (i,))

    def _bump(self, who: str, ip: str, day: str, kind: str, lim_who: int, lim_ip: int) -> bool:
        """공감·신고 같은 행동의 하루 상한(열쇠·접속 둘 다). 통과하면 둘 다 1 올린다."""
        ip_key = f"ip:{ip}"
        counts = []
        for w in (who, ip_key):
            row = self._conn.execute(
                "SELECT n FROM note_actions WHERE who_hash = ? AND day = ? AND kind = ?",
                (w, day, kind),
            ).fetchone()
            counts.append(int(row[0]) if row else 0)
        if counts[0] >= lim_who or counts[1] >= lim_ip:
            return False
        for w in (who, ip_key):
            self._conn.execute(
                "INSERT INTO note_actions (who_hash, day, kind, n) VALUES (?,?,?,1)"
                " ON CONFLICT(who_hash, day, kind) DO UPDATE SET n = n + 1",
                (w, day, kind),
            )
        return True

    @staticmethod
    def _out(r: sqlite3.Row, who: str | None, liked: bool) -> dict:
        return {
            "id": r["id"],
            "x": r["x"],
            "y": r["y"],
            "text": r["text"],
            "likes": r["likes"],
            "mine": who is not None and r["author_hash"] == who,
            "liked": liked,
            "created_at": r["created_at"],
        }

    # ---- 조회 ----
    async def list_for(self, place_id: str, who: str | None, now: int) -> list[dict]:
        def _do() -> list[dict]:
            rows = self._conn.execute(
                "SELECT * FROM notes WHERE place_id = ? AND hidden = 0 AND expires_at > ?"
                " ORDER BY id",
                (place_id, now),
            ).fetchall()
            liked: set[int] = set()
            if who is not None and rows:
                liked = {
                    r[0]
                    for r in self._conn.execute(
                        "SELECT note_id FROM note_likes WHERE who_hash = ?", (who,)
                    )
                }
            return [self._out(r, who, r["id"] in liked) for r in rows]

        return await self._run(_do)

    async def news(self, who: str, now: int) -> int:
        """내 살아 있는 쪽지에 지난번 이후 늘어난 공감 수. 알려 준 뒤에는 다시 세지 않는다."""

        def _do() -> int:
            rows = self._conn.execute(
                "SELECT id, likes, likes_seen FROM notes"
                " WHERE author_hash = ? AND hidden = 0 AND expires_at > ?",
                (who, now),
            ).fetchall()
            gained = 0
            for r in rows:
                gained += max(0, r["likes"] - r["likes_seen"])
                if r["likes"] != r["likes_seen"]:
                    self._conn.execute(
                        "UPDATE notes SET likes_seen = likes WHERE id = ?", (r["id"],)
                    )
            self._conn.commit()
            return gained

        return await self._run(_do)

    async def mark_seen(self, note_id: int) -> None:
        def _do() -> None:
            self._conn.execute("UPDATE notes SET likes_seen = likes WHERE id = ?", (note_id,))
            self._conn.commit()

        await self._run(_do)

    # ---- 쓰기 ----
    async def add(
        self,
        place_id: str,
        x: int,
        y: int,
        text: str,
        who: str,
        ip: str,
        day: str,
        now: int,
        *,
        ttl: int,
        place_max: int,
        limit_who: int,
        limit_ip: int,
    ) -> dict:
        """상한·자리 확인 뒤 저장(한 트랜잭션). 반환: {status, note?, evicted?}
        status: ok | daily_limit | tile_taken"""

        def _do() -> dict:
            n_who = self._conn.execute(
                "SELECT COUNT(*) FROM note_posts WHERE who_hash = ? AND day = ?", (who, day)
            ).fetchone()[0]
            n_ip = self._conn.execute(
                "SELECT COUNT(*) FROM note_posts WHERE ip_hash = ? AND day = ?", (ip, day)
            ).fetchone()[0]
            if n_who >= limit_who or n_ip >= limit_ip:
                return {"status": "daily_limit"}
            taken = self._conn.execute(
                "SELECT 1 FROM notes WHERE place_id = ? AND x = ? AND y = ?"
                " AND hidden = 0 AND expires_at > ?",
                (place_id, x, y, now),
            ).fetchone()
            if taken:
                return {"status": "tile_taken"}
            nid = self._conn.execute(
                "INSERT INTO notes (place_id, x, y, text, author_hash, created_at, expires_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (place_id, x, y, text, who, now, now + ttl),
            ).lastrowid
            self._conn.execute(
                "INSERT INTO note_posts (who_hash, ip_hash, day, created_at) VALUES (?,?,?,?)",
                (who, ip, day, now),
            )
            self._conn.execute(
                "DELETE FROM note_posts WHERE created_at < ?", (now - POST_KEEP_DAYS * 86400,)
            )
            # 만료된 것은 자리를 차지하지 않는다. 넘치면 가장 오래된 것부터 밀어낸다
            live = [
                r[0]
                for r in self._conn.execute(
                    "SELECT id FROM notes WHERE place_id = ? AND hidden = 0 AND expires_at > ?"
                    " ORDER BY created_at, id",
                    (place_id, now),
                )
            ]
            evicted = live[: max(0, len(live) - place_max)]
            self._delete(evicted)
            note = self._out(
                self._conn.execute("SELECT * FROM notes WHERE id = ?", (nid,)).fetchone(),
                who,
                False,
            )
            self._conn.commit()
            return {"status": "ok", "note": note, "evicted": evicted}

        return await self._run(_do)

    async def like(
        self,
        place_id: str,
        note_id: int,
        who: str,
        ip: str,
        day: str,
        now: int,
        *,
        limit_who: int,
        limit_ip: int,
    ) -> dict:
        """공감 켜기/끄기.
        반환: {status: liked|unliked|not_found|own_note|limit, likes?, author?}"""

        def _do() -> dict:
            r = self._live(note_id, now)
            if r is None or r["place_id"] != place_id:
                return {"status": "not_found"}
            if r["author_hash"] == who:
                return {"status": "own_note"}
            if not self._bump(who, ip, day, "like", limit_who, limit_ip):
                self._conn.commit()
                return {"status": "limit"}
            had = self._conn.execute(
                "SELECT 1 FROM note_likes WHERE note_id = ? AND who_hash = ?", (note_id, who)
            ).fetchone()
            if had:
                self._conn.execute(
                    "DELETE FROM note_likes WHERE note_id = ? AND who_hash = ?", (note_id, who)
                )
                self._conn.execute(
                    "UPDATE notes SET likes = MAX(0, likes - 1),"
                    " likes_seen = MIN(likes_seen, MAX(0, likes - 1)) WHERE id = ?",
                    (note_id,),
                )
            else:
                self._conn.execute(
                    "INSERT INTO note_likes (note_id, who_hash) VALUES (?,?)", (note_id, who)
                )
                self._conn.execute("UPDATE notes SET likes = likes + 1 WHERE id = ?", (note_id,))
            likes = self._conn.execute(
                "SELECT likes FROM notes WHERE id = ?", (note_id,)
            ).fetchone()[0]
            self._conn.commit()
            return {
                "status": "unliked" if had else "liked",
                "likes": likes,
                "author": r["author_hash"],
            }

        return await self._run(_do)

    async def report(
        self,
        place_id: str,
        note_id: int,
        who: str,
        ip: str,
        day: str,
        now: int,
        *,
        hide_count: int,
        limit_who: int,
        limit_ip: int,
    ) -> dict:
        """신고. 같은 사람의 중복 신고는 세지 않는다.
        숨김 기준: 서로 다른 열쇠 hide_count 명 이상이고
        서로 다른 접속(IP) 2곳 이상(열쇠만 여러 개 만들어 남의 쪽지를 지우는 것을 막는다).
        반환: {status: reported|duplicate|not_found|own_note|limit, hidden?}"""

        def _do() -> dict:
            r = self._live(note_id, now)
            if r is None or r["place_id"] != place_id:
                return {"status": "not_found"}
            if r["author_hash"] == who:
                return {"status": "own_note"}
            dup = self._conn.execute(
                "SELECT 1 FROM note_reports WHERE note_id = ? AND who_hash = ?", (note_id, who)
            ).fetchone()
            if dup:
                return {"status": "duplicate", "hidden": False}
            if not self._bump(who, ip, day, "report", limit_who, limit_ip):
                self._conn.commit()
                return {"status": "limit"}
            self._conn.execute(
                "INSERT INTO note_reports (note_id, who_hash, ip_hash) VALUES (?,?,?)",
                (note_id, who, ip),
            )
            keys, ips = self._conn.execute(
                "SELECT COUNT(DISTINCT who_hash), COUNT(DISTINCT ip_hash) FROM note_reports"
                " WHERE note_id = ?",
                (note_id,),
            ).fetchone()
            hidden = keys >= hide_count and ips >= 2
            if hidden:
                self._conn.execute("UPDATE notes SET hidden = 1 WHERE id = ?", (note_id,))
            self._conn.commit()
            return {"status": "reported", "hidden": hidden}

        return await self._run(_do)

    # ---- 정리 ----
    async def purge(self, now: int) -> list[tuple[str, int]]:
        """만료된 행(숨김 포함)을 지운다. 아직 화면에 있었을 (장소, id) 목록을 돌려준다."""

        def _do() -> list[tuple[str, int]]:
            rows = self._conn.execute(
                "SELECT id, place_id, hidden FROM notes WHERE expires_at <= ?", (now,)
            ).fetchall()
            self._delete([r["id"] for r in rows])
            self._conn.execute(
                "DELETE FROM note_actions WHERE day < ?",
                (_day_before(now),),
            )
            self._conn.commit()
            return [(r["place_id"], r["id"]) for r in rows if not r["hidden"]]

        return await self._run(_do)


def _day_before(now: int) -> str:
    return (datetime.fromtimestamp(now, KST) - timedelta(days=POST_KEEP_DAYS)).strftime("%Y-%m-%d")

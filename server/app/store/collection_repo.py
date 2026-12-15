"""수집첩 SQLite 저장소 (ADR-167). 열쇠·옮기기 코드·접속은 해시로만 저장한다.

제보 DB 파일을 같이 쓰되 연결은 따로 연다(FeedbackRepo 와 같은 방식).
"""

import asyncio
import sqlite3
from collections.abc import Callable
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS trinket_collections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS trinket_keys (
    key_hash TEXT PRIMARY KEY,
    collection_id INTEGER NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trinket_keys_col ON trinket_keys(collection_id);
CREATE TABLE IF NOT EXISTS trinket_items (
    collection_id INTEGER NOT NULL,
    trinket_key TEXT NOT NULL,
    count INTEGER NOT NULL DEFAULT 1,
    first_at INTEGER NOT NULL,
    PRIMARY KEY (collection_id, trinket_key)
);
CREATE TABLE IF NOT EXISTS trinket_grants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    collection_id INTEGER NOT NULL,
    ip_hash TEXT NOT NULL,
    day TEXT NOT NULL,
    trinket_key TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trinket_grants_col ON trinket_grants(collection_id, day);
CREATE INDEX IF NOT EXISTS idx_trinket_grants_ip ON trinket_grants(ip_hash, day);
CREATE TABLE IF NOT EXISTS trinket_transfers (
    collection_id INTEGER PRIMARY KEY,
    ver INTEGER NOT NULL,
    code_hash TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trinket_transfers_code ON trinket_transfers(code_hash);
"""

MAX_KEYS_PER_COLLECTION = 8  # 옮길 때마다 열쇠가 늘어나므로 가장 오래된 것부터 버린다
GRANT_KEEP_DAYS = 3


class CollectionRepo:
    def __init__(self, path: Path | str):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path, check_same_thread=False, timeout=15)
        self._conn.row_factory = sqlite3.Row
        self._lock = asyncio.Lock()
        self._conn.executescript(_SCHEMA)  # 모두 IF NOT EXISTS: 옛 운영 DB 에 추가형으로 붙는다
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    async def _run(self, fn):
        async with self._lock:
            return await asyncio.to_thread(fn)

    # ---- 조회 ----
    def _cid(self, key_hash: str) -> int | None:
        row = self._conn.execute(
            "SELECT collection_id FROM trinket_keys WHERE key_hash = ?", (key_hash,)
        ).fetchone()
        return int(row[0]) if row else None

    def _items(self, cid: int) -> dict[str, dict]:
        rows = self._conn.execute(
            "SELECT trinket_key, count, first_at FROM trinket_items WHERE collection_id = ?",
            (cid,),
        )
        return {r[0]: {"count": r[1], "first_at": r[2]} for r in rows}

    def _today(self, cid: int, ip_hash: str | None, day: str) -> tuple[int, int]:
        c = self._conn.execute(
            "SELECT COUNT(*) FROM trinket_grants WHERE collection_id = ? AND day = ?", (cid, day)
        ).fetchone()[0]
        i = 0
        if ip_hash is not None:
            i = self._conn.execute(
                "SELECT COUNT(*) FROM trinket_grants WHERE ip_hash = ? AND day = ?",
                (ip_hash, day),
            ).fetchone()[0]
        return int(c), int(i)

    async def view(self, key_hash: str | None, day: str) -> dict | None:
        """열쇠로 수집첩 내용. 모르는 열쇠·열쇠 없음은 None (수집첩을 만들지 않는다)."""
        if key_hash is None:
            return None

        def _do():
            cid = self._cid(key_hash)
            if cid is None:
                return None
            return {"items": self._items(cid), "granted_today": self._today(cid, None, day)[0]}

        return await self._run(_do)

    async def owns(self, key_hash: str, trinket_key: str) -> bool:
        def _do() -> bool:
            cid = self._cid(key_hash)
            if cid is None:
                return False
            row = self._conn.execute(
                "SELECT 1 FROM trinket_items WHERE collection_id = ? AND trinket_key = ?",
                (cid, trinket_key),
            ).fetchone()
            return row is not None

        return await self._run(_do)

    # ---- 지급 ----
    async def grant(
        self,
        key_hash: str,
        ip_hash: str,
        day: str,
        now: int,
        limit_collection: int,
        limit_ip: int,
        pick: Callable[[set[str]], str],
    ) -> dict:
        """하루 상한을 확인하고 1개 지급(한 트랜잭션, 락 안). 수집첩이 없으면 이때 만든다.

        반환: {status: granted|daily_done, trinket?, is_new?, granted_today, owned_count}
        """

        def _do() -> dict:
            cid = self._cid(key_hash)
            if cid is None:
                # 새 수집첩도 접속(IP) 상한 안에서만 만든다(남용 방지는 아래 상한 검사가 맡음)
                _, ip_n = self._today(-1, ip_hash, day)
                if ip_n >= limit_ip:
                    return {"status": "daily_done", "granted_today": 0, "owned_count": 0}
                cid = self._conn.execute(
                    "INSERT INTO trinket_collections (created_at) VALUES (?)", (now,)
                ).lastrowid
                self._conn.execute(
                    "INSERT INTO trinket_keys (key_hash, collection_id, created_at) VALUES (?,?,?)",
                    (key_hash, cid, now),
                )
            col_n, ip_n = self._today(cid, ip_hash, day)
            items = self._items(cid)
            if col_n >= limit_collection or ip_n >= limit_ip:
                self._conn.commit()
                return {"status": "daily_done", "granted_today": col_n, "owned_count": len(items)}
            key = pick(set(items))
            is_new = key not in items
            if is_new:
                self._conn.execute(
                    "INSERT INTO trinket_items (collection_id, trinket_key, count, first_at)"
                    " VALUES (?,?,1,?)",
                    (cid, key, now),
                )
            else:
                self._conn.execute(
                    "UPDATE trinket_items SET count = count + 1"
                    " WHERE collection_id = ? AND trinket_key = ?",
                    (cid, key),
                )
            self._conn.execute(
                "INSERT INTO trinket_grants (collection_id, ip_hash, day, trinket_key, created_at)"
                " VALUES (?,?,?,?,?)",
                (cid, ip_hash, day, key, now),
            )
            self._conn.execute(
                "DELETE FROM trinket_grants WHERE created_at < ?", (now - GRANT_KEEP_DAYS * 86400,)
            )
            self._conn.commit()
            return {
                "status": "granted",
                "trinket": key,
                "is_new": is_new,
                "granted_today": col_n + 1,
                "owned_count": len(items) + (1 if is_new else 0),
            }

        return await self._run(_do)

    # ---- 내 코드 / 옮기기 ----
    async def my_code(
        self,
        key_hash: str,
        derive: Callable[[int, int], str],
        hash_code: Callable[[str], str],
        *,
        reissue: bool = False,
    ) -> str | None:
        """이 수집첩의 '내 코드'. 처음이면 만들고,
        reissue 면 발급 번호를 올려 옛 코드를 즉시 무효로 한다.
        수집첩이 없으면 None. 코드 자체는 저장하지 않는다(번호와 해시만)."""

        def _do() -> str | None:
            cid = self._cid(key_hash)
            if cid is None:
                return None
            row = self._conn.execute(
                "SELECT ver FROM trinket_transfers WHERE collection_id = ?", (cid,)
            ).fetchone()
            ver = (int(row[0]) + 1) if (row and reissue) else (int(row[0]) if row else 1)
            code = derive(cid, ver)
            if row is None or reissue:
                self._conn.execute(
                    "INSERT INTO trinket_transfers (collection_id, ver, code_hash) VALUES (?,?,?)"
                    " ON CONFLICT(collection_id) DO UPDATE SET ver = excluded.ver,"
                    " code_hash = excluded.code_hash",
                    (cid, ver, hash_code(code)),
                )
                self._conn.commit()
            return code

        return await self._run(_do)

    async def redeem(self, code_hash: str, new_key_hash: str, now: int) -> str:
        """코드가 현재 '내 코드'면 새 열쇠를 그 수집첩에 붙인다(코드는 새로 받기 전까지 그대로).

        반환: ok | invalid(없음·옛 코드) | key_in_use(새 열쇠가 이미 다른 곳에 쓰임)
        """

        def _do() -> str:
            row = self._conn.execute(
                "SELECT collection_id FROM trinket_transfers WHERE code_hash = ?", (code_hash,)
            ).fetchone()
            if row is None:
                return "invalid"
            cid = int(row[0])
            existing = self._cid(new_key_hash)
            if existing is not None and existing != cid:
                return "key_in_use"
            if existing is None:
                self._conn.execute(
                    "INSERT INTO trinket_keys (key_hash, collection_id, created_at) VALUES (?,?,?)",
                    (new_key_hash, cid, now),
                )
                self._conn.execute(
                    "DELETE FROM trinket_keys WHERE collection_id = ? AND key_hash NOT IN ("
                    " SELECT key_hash FROM trinket_keys WHERE collection_id = ?"
                    " ORDER BY created_at DESC, rowid DESC LIMIT ?)",
                    (cid, cid, MAX_KEYS_PER_COLLECTION),
                )
                self._conn.commit()
            return "ok"

        return await self._run(_do)

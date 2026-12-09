"""SQLite 영속 로그 (sqlite3 + asyncio.to_thread). 마스킹된 텍스트만 저장한다."""

import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any

_SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    nickname TEXT,
    location_hint_masked TEXT,
    text_masked TEXT,
    result_json TEXT,
    weather_mood TEXT,
    is_fallback INTEGER,
    safety_flag INTEGER,
    created_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at);
"""


class SqliteReportRepo:
    def __init__(self, path: Path | str):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        # 단일 연결을 to_thread 로 공유하므로 check_same_thread=False + 락으로 직렬화
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = asyncio.Lock()
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    async def insert_report(
        self,
        *,
        session_id: str,
        nickname: str,
        location_hint_masked: str,
        text_masked: str,
        result: dict[str, Any],
        weather_mood: str,
        is_fallback: bool,
        safety_flag: bool,
        created_at: int,
    ) -> int:
        row = (
            session_id,
            nickname,
            location_hint_masked,
            text_masked,
            json.dumps(result, ensure_ascii=False),
            weather_mood,
            int(is_fallback),
            int(safety_flag),
            created_at,
        )

        def _do() -> int:
            cur = self._conn.execute(
                "INSERT INTO reports (session_id, nickname, location_hint_masked, text_masked,"
                " result_json, weather_mood, is_fallback, safety_flag, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                row,
            )
            self._conn.commit()
            return int(cur.lastrowid)

        async with self._lock:
            return await asyncio.to_thread(_do)

    async def delete_older_than(self, cutoff: int) -> int:
        """created_at 이 cutoff 보다 작은(오래된) 행을 삭제하고 삭제 건수를 돌려준다 (ADR-026)."""

        def _do() -> int:
            cur = self._conn.execute("DELETE FROM reports WHERE created_at < ?", (cutoff,))
            self._conn.commit()
            return int(cur.rowcount)

        async with self._lock:
            return await asyncio.to_thread(_do)

    async def recent_reports(self, limit: int = 10) -> list[dict[str, Any]]:
        """폴백·safety_flag 제외 최신순. 시간 제한 없음 (ADR-020)."""

        def _do() -> list[sqlite3.Row]:
            return self._conn.execute(
                "SELECT id, nickname, weather_mood, result_json, created_at FROM reports"
                " WHERE is_fallback = 0 AND safety_flag = 0"
                " ORDER BY created_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()

        async with self._lock:
            rows = await asyncio.to_thread(_do)
        out = []
        for r in rows:
            result = json.loads(r["result_json"])
            out.append(
                {
                    "report_id": r["id"],
                    "nickname": r["nickname"],
                    "weather_mood": r["weather_mood"],
                    "summary_line": result.get("summary_line", ""),
                    "board_callout": result.get("board_callout", ""),
                    "gear_props": list(result.get("gear_props", [])),
                    "created_at": r["created_at"],
                }
            )
        return out

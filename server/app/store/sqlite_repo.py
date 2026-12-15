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
    created_at INTEGER,
    region_code TEXT NOT NULL DEFAULT 'SEOUL_GANGNAM',
    place_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_reports_created_at ON reports(created_at);
"""

DEFAULT_REGION = "SEOUL_GANGNAM"

# 지역화 이전 DB(열 없음)에 추가형으로 붙인다(docs/10 §2.1). 열을 무시하면 되돌려진다.
_MIGRATIONS = (
    ("region_code", "TEXT NOT NULL DEFAULT 'SEOUL_GANGNAM'"),
    ("place_id", "TEXT"),
    ("job_id", "TEXT"),  # 비동기 제보 작업 번호(ADR-175). 재처리 때 중복 저장을 막는다
)
_INDEX = "CREATE INDEX IF NOT EXISTS idx_reports_region ON reports(region_code, created_at)"
_JOB_INDEX = (
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_reports_job ON reports(job_id) WHERE job_id IS NOT NULL"
)


class SqliteReportRepo:
    def __init__(self, path: Path | str):
        self._path = str(path)
        if self._path != ":memory:":
            Path(self._path).parent.mkdir(parents=True, exist_ok=True)
        # 단일 연결을 to_thread 로 공유하므로 check_same_thread=False + 락으로 직렬화
        # 웹과 제보 워커(ADR-175)가 같은 파일에 쓰므로 잠금 대기를 넉넉히 하고 WAL 로 둔다
        self._conn = sqlite3.connect(self._path, check_same_thread=False, timeout=15)
        self._conn.row_factory = sqlite3.Row
        self._lock = asyncio.Lock()
        if self._path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(_SCHEMA)
        self._migrate()
        self._conn.commit()

    def _migrate(self) -> None:
        """옛 DB 파일에 region_code·place_id 열과 인덱스를 더한다(여러 번 실행해도 안전)."""
        have = {r["name"] for r in self._conn.execute("PRAGMA table_info(reports)")}
        for col, decl in _MIGRATIONS:
            if col not in have:
                self._conn.execute(f"ALTER TABLE reports ADD COLUMN {col} {decl}")
        self._conn.execute(_INDEX)
        self._conn.execute(_JOB_INDEX)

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
        region_code: str = DEFAULT_REGION,
        place_id: str | None = None,
        job_id: str | None = None,
    ) -> int:
        """저장하고 id 를 돌려준다. job_id 가 이미 저장돼 있으면 새로 넣지 않고 그 id 를 준다."""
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
            region_code,
            place_id,
            job_id,
        )

        def _do() -> int:
            if job_id is not None:
                found = self._conn.execute(
                    "SELECT id FROM reports WHERE job_id = ?", (job_id,)
                ).fetchone()
                if found is not None:
                    return int(found["id"])
            cur = self._conn.execute(
                "INSERT INTO reports (session_id, nickname, location_hint_masked, text_masked,"
                " result_json, weather_mood, is_fallback, safety_flag, created_at,"
                " region_code, place_id, job_id)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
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

    async def recent_reports(
        self, limit: int = 10, region: str = DEFAULT_REGION
    ) -> list[dict[str, Any]]:
        """폴백·safety_flag 제외 최신순, 그 지역만. 시간 제한 없음 (ADR-020)."""

        def _do() -> list[sqlite3.Row]:
            return self._conn.execute(
                "SELECT id, nickname, weather_mood, result_json, created_at FROM reports"
                " WHERE is_fallback = 0 AND safety_flag = 0 AND region_code = ?"
                " ORDER BY created_at DESC, id DESC LIMIT ?",
                (region, limit),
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

    async def day_reports(
        self, region: str, since: int, until: int, limit: int = 5000
    ) -> list[tuple[int, str, list[str]]]:
        """[since, until] 구간의 집계 대상 제보 (created_at, weather_mood, keywords), 오래된 순.

        폴백·safety_flag·UNCLEAR 무드는 기존 집계 규칙대로 뺀다(ADR-131 오늘의 체감 기록).
        """

        def _do() -> list[sqlite3.Row]:
            return self._conn.execute(
                "SELECT created_at, weather_mood, result_json FROM reports"
                " WHERE is_fallback = 0 AND safety_flag = 0 AND weather_mood != 'UNCLEAR'"
                " AND region_code = ? AND created_at >= ? AND created_at <= ?"
                " ORDER BY created_at, id LIMIT ?",
                (region, since, until, limit),
            ).fetchall()

        async with self._lock:
            rows = await asyncio.to_thread(_do)
        out = []
        for r in rows:
            try:
                kws = json.loads(r["result_json"]).get("keywords", [])
            except (ValueError, AttributeError):
                kws = []
            out.append((r["created_at"], r["weather_mood"], [k for k in kws if isinstance(k, str)]))
        return out

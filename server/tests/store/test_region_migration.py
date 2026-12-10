"""지역화 이전 데이터가 강남에 그대로 남는다 (docs/10-regions.md §2.1)."""

import sqlite3

import pytest

from app.aggregator import build_board_snapshot
from app.config import Settings
from app.store import SqliteReportRepo, build_realtime_store

T0 = 1_800_000_000


@pytest.fixture
def settings():
    return Settings(_env_file=None, USE_FAKE_REDIS=True)


@pytest.fixture
async def store(settings):
    s = build_realtime_store(settings)
    yield s
    await s.aclose()


OLD_SCHEMA = """
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, nickname TEXT,
    location_hint_masked TEXT, text_masked TEXT, result_json TEXT, weather_mood TEXT,
    is_fallback INTEGER, safety_flag INTEGER, created_at INTEGER
);
CREATE INDEX idx_reports_created_at ON reports(created_at);
"""


async def test_old_db_file_boots_and_keeps_gangnam_reports(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    conn.execute(
        "INSERT INTO reports (session_id, nickname, location_hint_masked, text_masked,"
        " result_json, weather_mood, is_fallback, safety_flag, created_at)"
        " VALUES ('s','옛','','', '{\"summary_line\":\"옛 요약\"}', 'MILD_OK', 0, 0, ?)",
        (T0,),
    )
    conn.commit()
    conn.close()

    repo = SqliteReportRepo(path)
    rows = await repo.recent_reports(10)  # 지역 없음 = 강남
    assert [r["summary_line"] for r in rows] == ["옛 요약"]
    assert await repo.recent_reports(10, "SEOUL_JONGNO") == []
    cols = {r[1] for r in repo._conn.execute("PRAGMA table_info(reports)")}
    assert {"region_code", "place_id"} <= cols
    repo.close()

    repo = SqliteReportRepo(path)  # 두 번째 기동도 안전(멱등)
    assert len(await repo.recent_reports(10)) == 1
    repo.close()


async def test_legacy_redis_keys_move_to_gangnam(store, tmp_path, settings):
    r = store._r
    await r.zadd("wc:kw:events", {"1:칼바람": T0})
    await r.zadd("wc:mood:events", {"1:CHILLY_WIND": T0})
    await r.zadd("wc:prop:MUFFLER", {"s1": T0})
    await r.zadd("wc:prop:GLOVES", {"s2": T0})
    await r.expire("wc:kw:events", 3000)

    assert await store.migrate_legacy_keys() == 4
    assert not await r.exists("wc:kw:events", "wc:mood:events", "wc:prop:MUFFLER")
    assert 0 < await r.ttl("wc:r:SEOUL_GANGNAM:kw:events") <= 3000  # TTL 유지

    repo = SqliteReportRepo(tmp_path / "t.db")
    snap = await build_board_snapshot(store, repo, settings, T0 + 10)
    assert [k.keyword for k in snap.top_keywords] == ["칼바람"]
    assert snap.dominant_mood == "CHILLY_WIND"
    assert snap.prop_reporter_counts == {"MUFFLER": 1, "GLOVES": 1}
    other = await build_board_snapshot(store, repo, settings, T0 + 10, None, "SEOUL_JONGNO")
    assert other.top_keywords == [] and other.prop_reporter_counts == {}
    repo.close()

    assert await store.migrate_legacy_keys() == 0  # 멱등


async def test_migration_skips_when_new_key_exists(store):
    r = store._r
    await r.zadd("wc:kw:events", {"1:옛": T0})
    await r.zadd("wc:r:SEOUL_GANGNAM:kw:events", {"2:새": T0})
    assert await store.migrate_legacy_keys() == 0
    assert await r.zrange("wc:r:SEOUL_GANGNAM:kw:events", 0, -1) == ["2:새"]
    assert await r.exists("wc:kw:events")  # 옛 키는 그대로 두고 건너뜀


async def test_regions_isolated_in_store(store):
    await store.record_keywords(1, ["a"], T0, "SEOUL_JONGNO")
    await store.record_props("s1", ["UMBRELLA"], T0, "SEOUL_JONGNO")
    assert await store.keyword_events(T0 + 1) == []
    assert await store.prop_reporter_counts(T0 + 1) == {}
    assert len(await store.keyword_events(T0 + 1, "SEOUL_JONGNO")) == 1

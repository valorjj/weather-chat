import asyncio

import pytest

from app.aggregator import build_board_snapshot, dominant_gap_of
from app.config import Settings
from app.store import SqliteReportRepo, build_realtime_store

T0 = 1_800_000_000
MIN = 60


@pytest.fixture
def settings():
    return Settings(_env_file=None, USE_FAKE_REDIS=True)


@pytest.fixture
async def store(settings):
    s = build_realtime_store(settings)
    yield s
    await s.aclose()


@pytest.fixture
def repo(tmp_path):
    r = SqliteReportRepo(tmp_path / "sub" / "t.db")
    yield r
    r.close()


async def _insert(repo, created_at, *, fallback=False, safety=False, nick="a", mood="MILD_OK"):
    return await repo.insert_report(
        session_id="s",
        nickname=nick,
        location_hint_masked="",
        text_masked="***",
        result={"summary_line": "요약", "board_callout": "콜", "gear_props": ["MUFFLER"]},
        weather_mood=mood,
        is_fallback=fallback,
        safety_flag=safety,
        created_at=created_at,
    )


async def test_same_session_three_times_keeps_prop_inactive(store, repo, settings):  # ①
    for i in range(3):
        await store.record_props("s1", ["UMBRELLA"], T0 + i)
    snap = await build_board_snapshot(store, repo, settings, T0 + 10)
    assert snap.prop_reporter_counts == {"UMBRELLA": 1}
    assert snap.active_props == []


async def test_two_sessions_activate_prop(store, repo, settings):  # ②
    await store.record_props("s1", ["UMBRELLA", "NONE"], T0)
    await store.record_props("s2", ["UMBRELLA", "MUFFLER"], T0 + 5)
    snap = await build_board_snapshot(store, repo, settings, T0 + 10)
    assert snap.active_props == ["UMBRELLA"]
    assert snap.prop_reporter_counts == {"UMBRELLA": 2, "MUFFLER": 1}
    assert "NONE" not in snap.prop_reporter_counts


async def test_props_expire_after_window(store, repo, settings):  # ③
    await store.record_props("s1", ["UMBRELLA"], T0)
    await store.record_props("s2", ["UMBRELLA"], T0)
    assert (await build_board_snapshot(store, repo, settings, T0 + 59 * MIN)).active_props
    snap = await build_board_snapshot(store, repo, settings, T0 + 61 * MIN)
    assert snap.active_props == []
    assert snap.prop_reporter_counts == {}


async def test_cooldown_second_attempt_rejected(store):  # ④
    assert await store.try_acquire_cooldown("s1") == (True, 0)
    ok, retry = await store.try_acquire_cooldown("s1")
    assert not ok and 0 < retry <= 300
    assert (await store.try_acquire_cooldown("s2"))[0]


async def test_keys_have_expiry(store):
    await store.record_props("s1", ["UMBRELLA"], T0)
    await store.record_keywords(1, ["a"], T0)
    await store.record_mood(1, "MILD_OK", T0)
    for key in (
        "wc:r:SEOUL_GANGNAM:prop:UMBRELLA",
        "wc:r:SEOUL_GANGNAM:kw:events",
        "wc:r:SEOUL_GANGNAM:mood:events",
    ):
        assert 0 < await store._r.ttl(key) <= 3600 + 300


async def test_top_keywords_sorted_with_ties_and_limit(store, repo, settings):  # ⑤
    # 칼바람 3회, 우산 2회, 나머지 1회(등장 시각 다름), 총 10종 → 상위 8개
    await store.record_keywords(1, ["칼바람", "우산"], T0)
    await store.record_keywords(2, ["칼바람", "우산"], T0 + 1)
    await store.record_keywords(3, ["칼바람"], T0 + 2)
    for i, kw in enumerate(["k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8"]):
        await store.record_keywords(10 + i, [kw], T0 + 10 + i)
    snap = await build_board_snapshot(store, repo, settings, T0 + 100)
    got = [(k.keyword, k.count) for k in snap.top_keywords]
    assert len(got) == 8
    assert got[:2] == [("칼바람", 3), ("우산", 2)]
    assert [k for k, _ in got[2:]] == ["k8", "k7", "k6", "k5", "k4", "k3"]  # 동률 → 최근 순


async def test_same_keyword_twice_in_one_report_counts_once(store, repo, settings):
    await store.record_keywords(1, ["춥다", "춥다"], T0)
    snap = await build_board_snapshot(store, repo, settings, T0 + 1)
    assert snap.top_keywords[0].count == 1


async def test_keyword_with_colon(store, repo, settings):
    await store.record_keywords(1, ["a:b"], T0)
    snap = await build_board_snapshot(store, repo, settings, T0 + 1)
    assert snap.top_keywords[0].keyword == "a:b"


async def test_dominant_mood_excludes_unclear_and_defaults(store, repo, settings):  # ⑥
    snap = await build_board_snapshot(store, repo, settings, T0)
    assert snap.dominant_mood == "UNCLEAR"
    for i in range(3):
        await store.record_mood(i, "UNCLEAR", T0 + i)
    assert (await build_board_snapshot(store, repo, settings, T0 + 5)).dominant_mood == "UNCLEAR"
    await store.record_mood(10, "CHILLY_WIND", T0 + 10)
    await store.record_mood(11, "SUDDEN_RAIN", T0 + 11)
    await store.record_mood(12, "CHILLY_WIND", T0 + 12)
    await store.record_mood(13, "SUDDEN_RAIN", T0 + 13)
    # 동률 → 가장 최근
    snap = await build_board_snapshot(store, repo, settings, T0 + 20)
    assert snap.dominant_mood == "SUDDEN_RAIN"
    await store.record_mood(14, "CHILLY_WIND", T0 + 14)
    snap = await build_board_snapshot(store, repo, settings, T0 + 20)
    assert snap.dominant_mood == "CHILLY_WIND"


async def test_recent_reports_keep_old_and_exclude_fallback_safety(store, repo, settings):  # ⑥-1
    old = await _insert(repo, T0 - 3 * 3600, nick="old")
    await _insert(repo, T0, fallback=True, nick="fb")
    await _insert(repo, T0, safety=True, nick="sf")
    new = await _insert(repo, T0 + 10, nick="new")
    snap = await build_board_snapshot(store, repo, settings, T0 + 61 * MIN)
    assert [r.report_id for r in snap.recent_reports] == [new, old]
    assert snap.recent_reports[0].created_at.endswith("Z")
    assert snap.generated_at.endswith("Z")
    assert snap.recent_reports[0].summary_line == "요약"


async def test_recent_reports_limit_10(repo):
    for i in range(12):
        await _insert(repo, T0 + i)
    rows = await repo.recent_reports(10)
    assert len(rows) == 10 and rows[0]["created_at"] == T0 + 11


async def test_repo_stores_only_masked_text(repo):
    await _insert(repo, T0)
    cols = [r[1] for r in repo._conn.execute("PRAGMA table_info(reports)")]
    assert "text_masked" in cols and "text" not in cols


async def test_repo_concurrent_inserts(repo):
    ids = await asyncio.gather(*[_insert(repo, T0 + i) for i in range(20)])
    assert len(set(ids)) == 20


async def test_mood_counts_excludes_unclear(store, repo, settings):  # ADR-052
    for i, m in enumerate(["SUDDEN_RAIN", "UNCLEAR", "SUDDEN_RAIN", "CHILLY_WIND"]):
        await store.record_mood(i, m, T0 + i)
    snap = await build_board_snapshot(store, repo, settings, T0 + 10)
    assert snap.mood_counts == {"SUDDEN_RAIN": 2, "CHILLY_WIND": 1}


# ---- forecast_gap 집계 (ADR-131 3단계)
MUCH, COLD = "MUCH_COLDER_THAN_FORECAST", "COLDER_THAN_FORECAST"
SAME, WARM = "MATCHES_FORECAST", "WARMER_OR_HUMIDER_THAN_FORECAST"
WET = "UNEXPECTED_PRECIPITATION_OR_WIND"


def _ev(*gaps):
    return [(i, g, T0 + i) for i, g in enumerate(gaps)]


@pytest.mark.parametrize(
    ("gaps", "dominant"),
    [
        ([], "UNCLEAR"),
        ([COLD], "UNCLEAR"),  # 표본 1건
        ([COLD, COLD], COLD),
        ([COLD, WARM], "UNCLEAR"),  # 동률
        ([COLD, COLD, WARM, WET], COLD),  # 정확히 50%
        ([COLD, WARM, WET, SAME, SAME], "UNCLEAR"),  # 40% < 50%
        ([COLD, MUCH], MUCH),  # 더 추움 묶음: MUCH가 절반 이상
        ([COLD, COLD, MUCH], COLD),
        ([COLD, MUCH, MUCH], MUCH),
        ([COLD, MUCH, WARM, WARM], "UNCLEAR"),  # 묶음 2 = 묶음 2 동률
        ([WET] * 20, WET),
        ([SAME, SAME, WARM], SAME),
        (["BOGUS", "BOGUS"], "UNCLEAR"),  # 알 수 없는 값 무시
    ],
)
def test_dominant_gap_of(gaps, dominant):
    assert dominant_gap_of(_ev(*gaps))[0] == dominant


def test_dominant_gap_counts_raw_values():
    _, counts = dominant_gap_of(_ev(COLD, MUCH, MUCH, "BOGUS"))
    assert counts == {MUCH: 2, COLD: 1}


async def test_snapshot_gap_window_and_region(store, repo, settings):
    for i, g in enumerate([COLD, COLD, WARM]):
        await store.record_gap(i, g, T0 + i)
    await store.record_gap(9, WET, T0, "SEOUL_JONGNO")  # 다른 지역은 섞이지 않는다
    snap = await build_board_snapshot(store, repo, settings, T0 + 10)
    assert snap.dominant_gap == COLD
    assert snap.gap_counts == {COLD: 2, WARM: 1}
    old = await build_board_snapshot(store, repo, settings, T0 + 61 * MIN)  # 60분 지나면 빈다
    assert old.dominant_gap == "UNCLEAR"
    assert old.gap_counts == {}

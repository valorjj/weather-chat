"""오늘의 체감 기록(ADR-131): KST 시간대 경계, 합치기, 빈 날, 제외 규칙, API 캐시·지역."""

from datetime import UTC, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.diary import build_flow, kst_day_start, slot_of
from app.main import create_app
from app.store import SqliteReportRepo

KST = timezone(timedelta(hours=9))


def ts(h: int, m: int = 0, day: int = 10) -> int:
    return int(datetime(2026, 12, day, h, m, tzinfo=KST).timestamp())


@pytest.mark.parametrize(
    ("h", "m", "slot"),
    [
        (0, 0, "DAWN"), (5, 59, "DAWN"), (6, 0, "MORNING"), (10, 59, "MORNING"),
        (11, 0, "DAY"), (16, 59, "DAY"), (17, 0, "EVENING"), (20, 59, "EVENING"),
        (21, 0, "NIGHT"), (23, 59, "NIGHT"),
    ],
)
def test_slot_boundaries_kst(h, m, slot):
    assert slot_of(ts(h, m)) == slot


def test_slot_uses_kst_not_utc():
    # UTC 15:00 = KST 다음 날 00:00 → 새벽. UTC 14:59 = KST 23:59 → 밤
    utc_1500 = int(datetime(2026, 12, 9, 15, 0, tzinfo=UTC).timestamp())
    assert slot_of(utc_1500) == "DAWN"
    assert slot_of(utc_1500 - 1) == "NIGHT"
    assert kst_day_start(utc_1500) == utc_1500
    assert kst_day_start(utc_1500 - 1) == utc_1500 - 86400


def test_empty_day():
    assert build_flow([]) == []


def test_representative_mood_and_keyword():
    rows = [
        (ts(7), "BITING_COLD", ["칼바람", "추워"]),
        (ts(8), "BITING_COLD", ["칼바람"]),
        (ts(9), "CHILLY_WIND", ["쌀쌀"]),
    ]
    (g,) = build_flow(rows)
    assert (g.slots, g.mood, g.keyword, g.count, g.faint) == (
        ["MORNING"], "BITING_COLD", "칼바람", 3, False)


def test_mood_tie_goes_to_latest_and_keyword_from_that_mood():
    rows = [(ts(12), "HOT", ["덥다"]), (ts(13), "MILD_OK", ["포근"])]
    (g,) = build_flow(rows)
    assert (g.mood, g.keyword) == ("MILD_OK", "포근")


def test_consecutive_same_mood_merged_only_when_adjacent():
    rows = [
        (ts(7), "BITING_COLD", ["칼바람"]),
        (ts(8), "BITING_COLD", ["칼바람"]),
        (ts(12), "BITING_COLD", ["추워"]),
        (ts(13), "BITING_COLD", ["추워"]),
        (ts(14), "BITING_COLD", ["추워"]),
        (ts(18), "MILD_OK", ["포근"]),
        (ts(22), "BITING_COLD", ["칼바람"]),  # 저녁 다음 밤: 무드가 달라 따로
    ]
    flow = build_flow(rows)
    assert [(g.slots, g.mood) for g in flow] == [
        (["MORNING", "DAY"], "BITING_COLD"),
        (["EVENING"], "MILD_OK"),
        (["NIGHT"], "BITING_COLD"),
    ]
    assert flow[0].count == 5 and flow[0].keyword == "추워"  # 건수 많은 시간대 단어


def test_same_mood_with_empty_slot_between_not_merged():
    rows = [(ts(7), "HOT", ["덥다"]), (ts(18), "HOT", ["덥다"])]  # 낮 비어 있음
    assert [g.slots for g in build_flow(rows)] == [["MORNING"], ["EVENING"]]


def test_single_report_is_faint():
    (g,) = build_flow([(ts(7), "HOT", ["덥다"])])
    assert g.faint is True and g.count == 1


def test_unclear_excluded_and_blocked_keyword_dropped():
    rows = [
        (ts(7), "UNCLEAR", ["몰라"]),
        (ts(8), "HOT", ["010-1234-5678"]),  # 연락처는 키워드로 못 나간다(방어)
        (ts(9), "HOT", ["  "]),
    ]
    (g,) = build_flow(rows)
    assert g.mood == "HOT" and g.keyword is None and g.count == 2


# ---- 저장소·API


async def _add(repo, created_at, mood="MILD_OK", kws=("포근",), *, fb=False, safety=False,
               region="SEOUL_GANGNAM"):
    return await repo.insert_report(
        session_id="s", nickname="a", location_hint_masked="", text_masked="***",
        result={"keywords": list(kws), "summary_line": "", "board_callout": "", "gear_props": []},
        weather_mood=mood, is_fallback=fb, safety_flag=safety, created_at=created_at,
        region_code=region,
    )


async def test_day_reports_filters(tmp_path):
    repo = SqliteReportRepo(tmp_path / "d.db")
    now = ts(15)
    start = kst_day_start(now)
    await _add(repo, ts(7))  # 포함
    await _add(repo, start - 1)  # 어제 23:59:59 제외
    await _add(repo, start)  # 오늘 0시 정각 포함
    await _add(repo, ts(8), fb=True)
    await _add(repo, ts(8), safety=True)
    await _add(repo, ts(8), mood="UNCLEAR")
    await _add(repo, ts(8), region="SEOUL_SEOCHO")
    await _add(repo, now + 5)  # 미래 제외
    rows = await repo.day_reports("SEOUL_GANGNAM", start, now)
    assert [r[0] for r in rows] == [start, ts(7)]
    repo.close()


def _client(tmp_path, now):
    settings = Settings(_env_file=None, USE_FAKE_REDIS=True, LLM_PROVIDER="mock",
                        SQLITE_PATH=str(tmp_path / "t.db"), BOARD_REFRESH_SECONDS=0)
    app = create_app(settings)
    app.state.clock = lambda: now[0]
    return TestClient(app), app


def test_api_empty_and_invalid_region(tmp_path):
    now = [ts(15)]
    c, _ = _client(tmp_path, now)
    with c:
        r = c.get("/api/diary?region=SEOUL_GANGNAM")
        assert r.status_code == 200
        body = r.json()
        assert body["flow"] == [] and body["current_slot"] == "DAY" and body["date"] == "2026-12-10"
        assert c.get("/api/diary?region=NOPE").status_code == 422


def test_api_flow_cache_and_region(tmp_path):
    now = [ts(15)]
    c, app = _client(tmp_path, now)
    with c:
        def add(*a):  # 앱 루프와 따로, 같은 DB 파일에 동기 삽입
            import asyncio
            r = SqliteReportRepo(tmp_path / "t.db")
            asyncio.run(_add(r, *a))
            r.close()

        add(ts(7), "BITING_COLD", ["칼바람"])
        add(ts(12), "MILD_OK", ["포근"])
        body = c.get("/api/diary").json()
        assert [(g["slots"], g["mood"], g["keyword"]) for g in body["flow"]] == [
            (["MORNING"], "BITING_COLD", "칼바람"), (["DAY"], "MILD_OK", "포근")]
        add(ts(14), "MILD_OK", ["포근"])
        assert c.get("/api/diary").json()["flow"][1]["count"] == 1  # 45초 캐시
        now[0] += 46
        assert c.get("/api/diary").json()["flow"][1]["count"] == 2
        assert c.get("/api/diary?region=SEOUL_SEOCHO").json()["flow"] == []

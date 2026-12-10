"""현황판 스냅샷 집계 (docs/02-architecture.md §5.2)."""

from datetime import UTC, datetime

from pydantic import BaseModel

from app.config import Settings
from app.kma.models import KmaSnapshot
from app.store.realtime import DEFAULT_REGION, RealtimeStore
from app.store.sqlite_repo import SqliteReportRepo

PROP_ORDER = ("UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE")
TOP_KEYWORDS_LIMIT = 8
RECENT_REPORTS_LIMIT = 10


GAP_MIN_SAMPLES = 2  # 이 건수 미만이면 의견이 '뚜렷함'이 아니다
GAP_MIN_SHARE = 0.5  # 최다 의견이 전체의 이 비율 이상이어야 뚜렷하다
GAP_UNCLEAR = "UNCLEAR"
# 더 추움은 두 값을 합쳐 센다. '훨씬'(MUCH)은 합친 안에서 절반 이상일 때 강도로 쓴다.
_COLDER = ("MUCH_COLDER_THAN_FORECAST", "COLDER_THAN_FORECAST")
GAP_VALUES = (*_COLDER, "MATCHES_FORECAST", "WARMER_OR_HUMIDER_THAN_FORECAST",
              "UNEXPECTED_PRECIPITATION_OR_WIND")


class KeywordCount(BaseModel):
    keyword: str
    count: int


class RecentReport(BaseModel):
    report_id: int
    nickname: str
    weather_mood: str
    summary_line: str
    board_callout: str
    gear_props: list[str]
    created_at: str


class BoardSnapshot(BaseModel):
    region_code: str = "SEOUL_GANGNAM"
    window_minutes: int
    top_keywords: list[KeywordCount]
    active_props: list[str]
    prop_reporter_counts: dict[str, int]
    recent_reports: list[RecentReport]
    dominant_mood: str
    mood_counts: dict[str, int] = {}  # 60분 weather_mood별 제보 수(UNCLEAR 제외, ADR-052)
    gap_counts: dict[str, int] = {}  # 60분 forecast_gap별 제보 수(원값, ADR-131)
    # 뚜렷한 다수 의견: GAP_VALUES 중 하나, 아니면 UNCLEAR(표본 부족·의견 갈림)
    dominant_gap: str = GAP_UNCLEAR
    generated_at: str
    kma: KmaSnapshot | None = None  # 기상청 실황 (ADR-050). 비활성·데이터 없음이면 null


def dominant_mood_of(events: list[tuple[int, str, int]]) -> tuple[str, dict[str, int]]:
    """무드 이벤트(report_id, mood, ts) → (가장 많은 무드, 무드별 수). UNCLEAR 제외, 동률은 최근."""
    freq: dict[str, int] = {}
    last: dict[str, tuple[int, int]] = {}
    for rid, mood, ts in events:
        if mood == "UNCLEAR":
            continue
        freq[mood] = freq.get(mood, 0) + 1
        last[mood] = max(last.get(mood, (0, 0)), (ts, rid))
    dominant = max(freq, key=lambda m: (freq[m], last[m])) if freq else "UNCLEAR"
    return dominant, freq


def dominant_gap_of(events: list[tuple[int, str, int]]) -> tuple[str, dict[str, int]]:
    """gap 이벤트(report_id, gap, ts) → (뚜렷한 다수 의견, gap별 수).

    알 수 없는 값은 무시한다. 의견은 4묶음(더 추움·비슷함·더 더움/습함·예상 못한 비바람)으로 세고,
    표본 GAP_MIN_SAMPLES건 이상이고 단독 최다가 GAP_MIN_SHARE 이상일 때만 뚜렷하다(동률 제외).
    더 추움 묶음이면 MUCH_COLDER가 묶음의 절반 이상일 때 MUCH_COLDER, 아니면 COLDER를 돌려준다.
    """
    freq = {g: 0 for g in GAP_VALUES}
    for _rid, gap, _ts in events:
        if gap in freq:
            freq[gap] += 1
    counts = {g: n for g, n in freq.items() if n}
    total = sum(counts.values())
    cold = sum(freq[g] for g in _COLDER)
    groups = {
        "COLDER": cold,
        "MATCHES_FORECAST": freq["MATCHES_FORECAST"],
        "WARMER_OR_HUMIDER_THAN_FORECAST": freq["WARMER_OR_HUMIDER_THAN_FORECAST"],
        "UNEXPECTED_PRECIPITATION_OR_WIND": freq["UNEXPECTED_PRECIPITATION_OR_WIND"],
    }
    top = max(groups.values())
    leaders = [g for g, n in groups.items() if n == top]
    if total < GAP_MIN_SAMPLES or len(leaders) != 1 or top / total < GAP_MIN_SHARE:
        return GAP_UNCLEAR, counts
    lead = leaders[0]
    if lead != "COLDER":
        return lead, counts
    much = freq["MUCH_COLDER_THAN_FORECAST"]
    return ("MUCH_COLDER_THAN_FORECAST" if much * 2 >= cold else "COLDER_THAN_FORECAST"), counts


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, UTC).isoformat().replace("+00:00", "Z")


async def build_board_snapshot(
    store: RealtimeStore,
    repo: SqliteReportRepo,
    settings: Settings,
    now: int,
    kma: KmaSnapshot | None = None,
    region: str = DEFAULT_REGION,
) -> BoardSnapshot:
    counts = await store.prop_reporter_counts(now, region)
    ordered_counts = {p: counts[p] for p in PROP_ORDER if counts.get(p, 0) >= 1}
    active = [p for p, n in ordered_counts.items() if n >= settings.PROP_MIN_DISTINCT_REPORTERS]

    # 키워드: 제보 단위 빈도 내림차순, 동률은 가장 최근 등장(시각, report_id) 우선
    freq: dict[str, int] = {}
    last: dict[str, tuple[int, int]] = {}
    for rid, kw, ts in await store.keyword_events(now, region):
        freq[kw] = freq.get(kw, 0) + 1
        last[kw] = max(last.get(kw, (0, 0)), (ts, rid))
    top = sorted(freq, key=lambda k: (-freq[k], tuple(-v for v in last[k])))[:TOP_KEYWORDS_LIMIT]

    dominant, mood_freq = dominant_mood_of(await store.mood_events(now, region))

    dominant_gap, gap_freq = dominant_gap_of(await store.gap_events(now, region))

    recent = await repo.recent_reports(RECENT_REPORTS_LIMIT, region)
    return BoardSnapshot(
        region_code=region,
        window_minutes=settings.PROP_WINDOW_MINUTES,
        top_keywords=[KeywordCount(keyword=k, count=freq[k]) for k in top],
        active_props=active,
        prop_reporter_counts=ordered_counts,
        recent_reports=[RecentReport(**{**r, "created_at": _iso(r["created_at"])}) for r in recent],
        dominant_mood=dominant,
        mood_counts=dict(sorted(mood_freq.items(), key=lambda kv: -kv[1])),
        gap_counts=gap_freq,
        dominant_gap=dominant_gap,
        generated_at=_iso(now),
        kma=kma,
    )

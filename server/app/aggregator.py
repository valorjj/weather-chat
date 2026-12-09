"""현황판 스냅샷 집계 (docs/02-architecture.md §5.2)."""

from datetime import UTC, datetime

from pydantic import BaseModel

from app.config import Settings
from app.kma.models import KmaSnapshot
from app.store.realtime import RealtimeStore
from app.store.sqlite_repo import SqliteReportRepo

PROP_ORDER = ("UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE")
TOP_KEYWORDS_LIMIT = 8
RECENT_REPORTS_LIMIT = 10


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
    generated_at: str
    kma: KmaSnapshot | None = None  # 기상청 실황 (ADR-050). 비활성·데이터 없음이면 null


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, UTC).isoformat().replace("+00:00", "Z")


async def build_board_snapshot(
    store: RealtimeStore,
    repo: SqliteReportRepo,
    settings: Settings,
    now: int,
    kma: KmaSnapshot | None = None,
) -> BoardSnapshot:
    counts = await store.prop_reporter_counts(now)
    ordered_counts = {p: counts[p] for p in PROP_ORDER if counts.get(p, 0) >= 1}
    active = [p for p, n in ordered_counts.items() if n >= settings.PROP_MIN_DISTINCT_REPORTERS]

    # 키워드: 제보 단위 빈도 내림차순, 동률은 가장 최근 등장(시각, report_id) 우선
    freq: dict[str, int] = {}
    last: dict[str, tuple[int, int]] = {}
    for rid, kw, ts in await store.keyword_events(now):
        freq[kw] = freq.get(kw, 0) + 1
        last[kw] = max(last.get(kw, (0, 0)), (ts, rid))
    top = sorted(freq, key=lambda k: (-freq[k], tuple(-v for v in last[k])))[:TOP_KEYWORDS_LIMIT]

    mood_freq: dict[str, int] = {}
    mood_last: dict[str, tuple[int, int]] = {}
    for rid, mood, ts in await store.mood_events(now):
        if mood == "UNCLEAR":
            continue
        mood_freq[mood] = mood_freq.get(mood, 0) + 1
        mood_last[mood] = max(mood_last.get(mood, (0, 0)), (ts, rid))
    dominant = (
        max(mood_freq, key=lambda m: (mood_freq[m], mood_last[m])) if mood_freq else "UNCLEAR"
    )

    recent = await repo.recent_reports(RECENT_REPORTS_LIMIT)
    return BoardSnapshot(
        window_minutes=settings.PROP_WINDOW_MINUTES,
        top_keywords=[KeywordCount(keyword=k, count=freq[k]) for k in top],
        active_props=active,
        prop_reporter_counts=ordered_counts,
        recent_reports=[RecentReport(**{**r, "created_at": _iso(r["created_at"])}) for r in recent],
        dominant_mood=dominant,
        mood_counts=dict(sorted(mood_freq.items(), key=lambda kv: -kv[1])),
        generated_at=_iso(now),
        kma=kma,
    )

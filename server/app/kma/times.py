"""발표시각 계산 (순수 함수, KST 기준). 활용가이드 '예보 발표시각' 규칙.

- 초단기실황: 정시 발표, API 는 매시 10분 이후 제공 → 10분 전이면 직전 시각.
- 초단기예보: HH30 발표, 45분 이후 제공.
- 단기예보: 02·05·08·11·14·17·20·23시 발표, 10분 이후 제공.
"""

from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
VILAGE_HOURS = (2, 5, 8, 11, 14, 17, 20, 23)


def to_kst(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, KST)


def ncst_base(now: datetime) -> datetime:
    return (now - timedelta(minutes=10)).replace(minute=0, second=0, microsecond=0)


def ultra_fcst_base(now: datetime) -> datetime:
    t = now - timedelta(minutes=15)
    if t.minute >= 30:
        return t.replace(minute=30, second=0, microsecond=0)
    return (t - timedelta(hours=1)).replace(minute=30, second=0, microsecond=0)


def vilage_base(now: datetime) -> datetime:
    t = now - timedelta(minutes=10)
    hours = [h for h in VILAGE_HOURS if h <= t.hour]
    if hours:
        return t.replace(hour=hours[-1], minute=0, second=0, microsecond=0)
    return (t - timedelta(days=1)).replace(hour=23, minute=0, second=0, microsecond=0)


def daily_vilage_base(now: datetime) -> datetime:
    """오늘의 최저·최고기온(TMN/TMX)이 모두 들어 있는 오늘 02시 발표(02:10 전이면 어제 23시)."""
    t = now - timedelta(minutes=10)
    if t.hour >= 2:
        return t.replace(hour=2, minute=0, second=0, microsecond=0)
    return (t - timedelta(days=1)).replace(hour=23, minute=0, second=0, microsecond=0)


def date_str(dt: datetime) -> str:
    return dt.strftime("%Y%m%d")


def time_str(dt: datetime) -> str:
    return dt.strftime("%H%M")

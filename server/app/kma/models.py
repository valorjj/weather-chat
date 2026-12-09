"""정규화된 기상청 실황 모델. 클라이언트에는 이 모양만 나간다(키·원본 응답 없음)."""

from typing import Literal

from pydantic import BaseModel

Precip = Literal[
    "NONE", "RAIN", "RAIN_SNOW", "SNOW", "SHOWER", "DRIZZLE", "DRIZZLE_SNOW", "SNOW_FLURRY"
]
Sky = Literal["CLEAR", "PARTLY_CLOUDY", "CLOUDY"]

# 초단기 강수형태(PTY) 코드표 (활용가이드). 알 수 없는 코드는 NONE 으로 둔다.
PTY_MAP: dict[int, Precip] = {
    0: "NONE", 1: "RAIN", 2: "RAIN_SNOW", 3: "SNOW",
    4: "SHOWER", 5: "DRIZZLE", 6: "DRIZZLE_SNOW", 7: "SNOW_FLURRY",
}  # fmt: skip
SKY_MAP: dict[int, Sky] = {1: "CLEAR", 3: "PARTLY_CLOUDY", 4: "CLOUDY"}


class HourlyForecast(BaseModel):
    time: str  # KST ISO (예: 2026-12-09T15:00:00+09:00)
    sky: Sky | None = None
    precip: Precip = "NONE"
    temp_c: float | None = None


class KmaSnapshot(BaseModel):
    source: str = "기상청"
    observed_at: str  # 실황 발표 기준 시각 (KST ISO)
    temp_c: float | None = None
    feels_like_c: float | None = None  # 계산값 (app.kma.feel)
    rain_mm: float | None = None  # 1시간 강수량
    precip: Precip = "NONE"
    sky: Sky | None = None  # 초단기예보 가장 가까운 시각 값 (실황에는 하늘이 없다)
    humidity: int | None = None
    wind_speed: float | None = None  # m/s
    wind_dir_deg: int | None = None
    wind_dir_label: str | None = None  # 예: 북서풍
    temp_min: float | None = None  # 오늘
    temp_max: float | None = None
    pop: int | None = None  # 강수확률 %
    hourly: list[HourlyForecast] = []
    fetched_at: str  # 마지막 성공 시각 (UTC ISO)
    stale: bool = False


class ForecastHour(BaseModel):
    """시간대별 예보 한 칸(1시간). 단기예보 기준이며 가까운 시각은 초단기예보로 덮어쓴다."""

    time: str  # KST ISO 정시
    sky: Sky | None = None
    precip: Precip = "NONE"
    temp_c: float | None = None
    pop: int | None = None  # 강수확률 %
    rain_mm: float | None = None  # 1시간 강수량(범위는 상한, '1mm 미만'은 0.1)
    snow_cm: float | None = None  # 1시간 신적설
    humidity: int | None = None
    wind_speed: float | None = None  # m/s
    wind_dir_deg: int | None = None
    src: Literal["short", "ultra"] = "short"


class ForecastDay(BaseModel):
    date: str  # YYYY-MM-DD (KST)
    temp_min: float | None = None
    temp_max: float | None = None
    hours: list[ForecastHour] = []


class KmaForecast(BaseModel):
    """GET /api/kma/forecast 응답. 데이터가 없으면 available=False + reason."""

    source: str = "기상청"
    available: bool = False
    reason: str | None = None  # disabled | pending | no_data
    announced_at: str | None = None  # 단기예보 발표 기준 시각 (KST ISO)
    fetched_at: str | None = None
    stale: bool = False
    days: list[ForecastDay] = []

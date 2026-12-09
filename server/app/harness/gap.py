"""forecast_gap 서버 계산 (ADR-067).

모델에는 기상청 실황을 주지 않는다(제보 해석 오염 방지). 모델이 낸 분위기와 실황(체감 기온·강수)을
규칙 표로 견주어 `forecast_gap`을 정한다. 실황이 없거나 오래됐으면 모델 값을 그대로 둔다.

| 분위기 | 조건 | gap |
|---|---|---|
| HOT·HUMID_STUFFY | 체감 ≥ 25°C | MATCHES_FORECAST |
|  | 체감 < 25°C | WARMER_OR_HUMIDER_THAN_FORECAST |
| BITING_COLD·CHILLY_WIND | 체감 ≤ 8°C | MATCHES_FORECAST |
|  | 8 < 체감 ≤ 17°C | COLDER_THAN_FORECAST |
|  | 체감 > 17°C | MUCH_COLDER_THAN_FORECAST |
| SUDDEN_RAIN·HEAVY_RAIN_WIND·SNOW_SLIPPERY | 실황 강수 없음 | UNEXPECTED_PRECIPITATION_OR_WIND |
|  | 실황 강수 있음 | MATCHES_FORECAST |
| MILD_OK·UNCLEAR | - | MATCHES_FORECAST |

제보가 '예보/예상/생각보다'를 직접 말하면 방향 쪽으로 한 단계 올린다('훨씬·너무·엄청'이면 최대).
"""

import re

from app.kma.models import KmaSnapshot

HOT_MATCH_MIN = 25.0
COLD_MATCH_MAX = 8.0
COLD_MUCH_MIN = 17.0

_PRECIP_MOODS = {"SUDDEN_RAIN", "HEAVY_RAIN_WIND", "SNOW_SLIPPERY"}
_CLAIM = re.compile(r"(?:예보|예상|생각|기대)보다")
_STRONG = re.compile(r"훨씬|너무|엄청|많이|완전")
_COLD_RANK = ["MATCHES_FORECAST", "COLDER_THAN_FORECAST", "MUCH_COLDER_THAN_FORECAST"]


def _cold_gap(feel: float) -> str:
    if feel <= COLD_MATCH_MAX:
        return "MATCHES_FORECAST"
    return "MUCH_COLDER_THAN_FORECAST" if feel > COLD_MUCH_MIN else "COLDER_THAN_FORECAST"


def compute_gap(mood: str, kma: KmaSnapshot | None, text: str = "") -> str | None:
    """계산한 gap. 근거(실황)가 없으면 None(모델 값 유지)."""
    if kma is None or kma.stale:
        return None
    feel = kma.feels_like_c if kma.feels_like_c is not None else kma.temp_c
    gap: str | None
    if mood in _PRECIP_MOODS:
        gap = "MATCHES_FORECAST" if kma.precip != "NONE" else "UNEXPECTED_PRECIPITATION_OR_WIND"
    elif mood in {"HOT", "HUMID_STUFFY"}:
        if feel is None:
            return None
        gap = "MATCHES_FORECAST" if feel >= HOT_MATCH_MIN else "WARMER_OR_HUMIDER_THAN_FORECAST"
    elif mood in {"BITING_COLD", "CHILLY_WIND"}:
        if feel is None:
            return None
        gap = _cold_gap(feel)
        if _CLAIM.search(text):
            rank = _COLD_RANK.index(gap)
            bump = 2 if _STRONG.search(text) else 1
            gap = _COLD_RANK[min(rank + bump, 2)]
        return gap
    else:
        return "MATCHES_FORECAST"
    if gap == "MATCHES_FORECAST" and mood in {"HOT", "HUMID_STUFFY"} and _CLAIM.search(text):
        gap = "WARMER_OR_HUMIDER_THAN_FORECAST"
    return gap


def apply_gap(data: dict, kma: KmaSnapshot | None, text: str) -> tuple[dict, str | None]:
    """gap을 계산해 덮어쓴 사본과 로그용 변경 문자열(바뀌었을 때만)을 돌려준다."""
    if data.get("safety_flag") is True:
        return data, None
    gap = compute_gap(str(data.get("weather_mood", "")), kma, text)
    if gap is None or gap == data.get("forecast_gap"):
        return data, None
    note = f"gap {data.get('forecast_gap')}→{gap}"
    return {**data, "forecast_gap": gap}, note

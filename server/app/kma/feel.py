"""체감온도 계산 (기상청 공식).

- 겨울(기온 10℃ 이하, 풍속 1.3m/s 이상): 13.12 + 0.6215T − 11.37V^0.16 + 0.3965·V^0.16·T (V: km/h)
- 여름(기온 25℃ 이상, 습도 있음): Stull 습구온도 기반 식 (기상청 여름철 체감온도)
- 그 외: 기온 그대로.
"""

import math


def feels_like(temp_c: float | None, wind_ms: float | None, humidity: float | None) -> float | None:
    if temp_c is None:
        return None
    t = temp_c
    if t <= 10 and wind_ms is not None and wind_ms >= 1.3:
        v = wind_ms * 3.6
        return round(13.12 + 0.6215 * t - 11.37 * v**0.16 + 0.3965 * v**0.16 * t, 1)
    if t >= 25 and humidity is not None and 0 < humidity <= 100:
        rh = humidity
        tw = (
            t * math.atan(0.151977 * (rh + 8.313659) ** 0.5)
            + math.atan(t + rh)
            - math.atan(rh - 1.676331)
            + 0.00391838 * rh**1.5 * math.atan(0.023101 * rh)
            - 4.686035
        )
        return round(
            -0.2442 + 0.55399 * tw + 0.45535 * t - 0.0022 * tw * tw + 0.00278 * tw * t + 3.0, 1
        )
    return round(t, 1)


_DIRS = ("북", "북동", "동", "남동", "남", "남서", "서", "북서")


def wind_dir_label(deg: float | None) -> str | None:
    """풍향(바람이 불어오는 방향, 도) → '북서풍' 같은 8방위 표기."""
    if deg is None:
        return None
    return _DIRS[int(((deg % 360) + 22.5) // 45) % 8] + "풍"

"""기상청 제공자: 인터페이스 + 실제(httpx) + Mock. 키·요청 URL 은 로그·예외에 절대 남기지 않는다."""

import logging
import math
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, Protocol
from urllib.parse import unquote

import httpx

from app.config import Settings
from app.kma.feel import feels_like, wind_dir_label
from app.kma.models import (
    PTY_MAP,
    SKY_MAP,
    ForecastDay,
    ForecastHour,
    HourlyForecast,
    KmaForecast,
    KmaSnapshot,
)  # fmt: skip
from app.kma.times import (
    KST,
    daily_vilage_base,
    date_str,
    ncst_base,
    time_str,
    ultra_fcst_base,
    vilage_base,
)  # fmt: skip

# httpx 는 INFO 로 요청 URL(= serviceKey 포함)을 찍는다 → 막는다.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

HOURLY_COUNT = 5


def _slot(iso: str) -> str:
    """ISO 시각 → 'YYYYMMDDHH00' (정시 비교용)."""
    return iso[:13].replace("-", "").replace("T", "") + "00"


class KmaError(Exception):
    """수집 실패. 메시지에는 키·URL 이 들어가지 않는다."""


class KmaProvider(Protocol):
    async def fetch(self, now: datetime) -> KmaSnapshot: ...
    def forecast(self, now: datetime) -> KmaForecast | None:
        """직전 fetch 에서 받아 둔 응답으로 시간대별 예보를 만든다(네트워크 호출 없음)."""
        ...

    async def aclose(self) -> None: ...


# ---- 응답 해석 (순수 함수) -------------------------------------------------


def _num(v: Any) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f <= -900 else f  # -999 등 결측


def _rain(v: Any) -> float | None:
    """RN1/PCP: '강수없음'·'-' 은 0, '1mm 미만' 은 0.5 로 근사하지 않고 0.1 로 둔다."""
    if v in (None, "", "-", "강수없음"):
        return 0.0
    s = str(v)
    if "미만" in s:
        return 0.1
    return _num(s.replace("mm", ""))


def parse_amount(v: Any, none_words: tuple[str, ...] = ("강수없음", "적설없음")) -> float | None:
    """PCP(mm)·SNO(cm) 문자열 → 숫자. '강수없음'·'적설없음'·'-' 은 0, '1mm 미만' 은 0.1,
    '30.0~50.0mm' 는 상한 50.0, '50.0mm 이상' 은 50.0, '2.5mm' 는 2.5. 해석 못 하면 None."""
    if v is None:
        return None
    s = str(v).strip()
    if s in ("", "-") or s in none_words:
        return 0.0
    if "미만" in s:
        return 0.1
    nums = re.findall(r"\d+(?:\.\d+)?", s)
    return float(nums[-1]) if nums else None


def parse_items(payload: Any) -> list[dict]:
    """공공데이터포털 JSON 응답 → item 목록. 오류 코드·모양 이상이면 KmaError."""
    try:
        resp = payload["response"]
        code = str(resp["header"]["resultCode"])
    except (KeyError, TypeError):
        raise KmaError("응답 형식이 올바르지 않습니다") from None
    if code != "00":
        msg = str(resp.get("header", {}).get("resultMsg", ""))[:60]
        raise KmaError(f"기상청 오류 resultCode={code} {msg}".strip())
    items = (resp.get("body") or {}).get("items")
    if not items:  # 데이터 없음(03)은 위에서 걸리지만 빈 items 도 방어
        return []
    item = items.get("item", []) if isinstance(items, dict) else []
    return item if isinstance(item, list) else [item]


def parse_ncst(items: list[dict]) -> dict:
    obs = {i["category"]: i.get("obsrValue") for i in items if "category" in i}
    if "T1H" not in obs:
        raise KmaError("초단기실황에 기온이 없습니다")
    return {
        "temp_c": _num(obs.get("T1H")),
        "rain_mm": _rain(obs.get("RN1")),
        "precip": PTY_MAP.get(int(_num(obs.get("PTY")) or 0), "NONE"),
        "humidity": None if _num(obs.get("REH")) is None else int(_num(obs.get("REH"))),  # type: ignore[arg-type]
        "wind_speed": _num(obs.get("WSD")),
        "wind_dir_deg": None if _num(obs.get("VEC")) is None else int(_num(obs.get("VEC"))),  # type: ignore[arg-type]
    }


def _fcst_rows(items: list[dict]) -> dict[str, dict[str, Any]]:
    """{'YYYYMMDDHHMM': {category: value}} 시각 오름차순."""
    rows: dict[str, dict[str, Any]] = {}
    for i in items:
        try:
            key = f"{i['fcstDate']}{i['fcstTime']}"
            rows.setdefault(key, {})[i["category"]] = i["fcstValue"]
        except KeyError:
            continue
    return dict(sorted(rows.items()))


def parse_ultra_fcst(items: list[dict], now: datetime) -> list[HourlyForecast]:
    out: list[HourlyForecast] = []
    floor = now.strftime("%Y%m%d%H00")
    for key, cat in _fcst_rows(items).items():
        if key < floor:
            continue
        dt = datetime.strptime(key, "%Y%m%d%H%M").replace(tzinfo=KST)
        sky = SKY_MAP.get(int(_num(cat.get("SKY")) or 0))
        out.append(
            HourlyForecast(
                time=dt.isoformat(),
                sky=sky,
                precip=PTY_MAP.get(int(_num(cat.get("PTY")) or 0), "NONE"),
                temp_c=_num(cat.get("T1H")),
            )
        )
    return out[:HOURLY_COUNT]


def parse_vilage(items: list[dict], now: datetime) -> dict:
    """오늘의 TMN/TMX 와 현재 시각 이후 가장 가까운 POP."""
    today = date_str(now)
    tmn = tmx = pop = None
    floor = now.strftime("%Y%m%d%H00")
    for i in sorted(items, key=lambda x: (x.get("fcstDate", ""), x.get("fcstTime", ""))):
        cat, d, t = i.get("category"), i.get("fcstDate"), i.get("fcstTime", "")
        if d == today and cat == "TMN":
            tmn = _num(i.get("fcstValue"))
        elif d == today and cat == "TMX":
            tmx = _num(i.get("fcstValue"))
        elif cat == "POP" and pop is None and f"{d}{t}" >= floor:
            v = _num(i.get("fcstValue"))
            pop = None if v is None else int(v)
    return {"temp_min": tmn, "temp_max": tmx, "pop": pop}


def build_snapshot(
    now: datetime, base: datetime, ncst: dict, hourly: list[HourlyForecast], daily: dict
) -> KmaSnapshot:
    sky = next((h.sky for h in hourly if h.sky), None)
    return KmaSnapshot(
        observed_at=base.isoformat(),
        **ncst,
        feels_like_c=feels_like(ncst["temp_c"], ncst["wind_speed"], ncst["humidity"]),
        wind_dir_label=wind_dir_label(ncst["wind_dir_deg"]),
        sky=sky,
        hourly=hourly,
        temp_min=daily.get("temp_min"),
        temp_max=daily.get("temp_max"),
        pop=daily.get("pop"),
        fetched_at=now.astimezone(KST).isoformat(),
    )


def _int(v: Any) -> int | None:
    f = _num(v)
    return None if f is None else int(f)


def _hour_from(cat: dict[str, Any], key: str, ultra: bool) -> ForecastHour:
    dt = datetime.strptime(key, "%Y%m%d%H%M").replace(tzinfo=KST)
    return ForecastHour(
        time=dt.isoformat(),
        sky=SKY_MAP.get(_int(cat.get("SKY")) or 0),
        precip=PTY_MAP.get(_int(cat.get("PTY")) or 0, "NONE"),
        temp_c=_num(cat.get("T1H" if ultra else "TMP")),
        pop=_int(cat.get("POP")),
        rain_mm=parse_amount(cat.get("RN1" if ultra else "PCP")),
        snow_cm=parse_amount(cat.get("SNO")),
        humidity=_int(cat.get("REH")),
        wind_speed=_num(cat.get("WSD")),
        wind_dir_deg=_int(cat.get("VEC")),
        src="ultra" if ultra else "short",
    )


def build_forecast(
    vilage_items: list[dict],
    ultra_items: list[dict],
    now: datetime,
    *,
    announced: datetime | None,
    daily: dict | None = None,
) -> KmaForecast:
    """단기예보 1시간 간격 값(오늘·내일, KST)에 초단기예보를 덮어써 시간대별 예보를 만든다.

    초단기예보에 없는 항목(POP·SNO)은 단기예보 값을 유지한다.
    오늘 최저·최고는 daily(02시 발표 기준)로 보강.
    """
    now = now.astimezone(KST)
    today, tomorrow = date_str(now), date_str(now + timedelta(days=1))
    wanted = {today, tomorrow}
    short = _fcst_rows(vilage_items)
    ultra = _fcst_rows(ultra_items)
    hours: dict[str, ForecastHour] = {}
    for key, cat in short.items():
        if key[:8] in wanted and "TMP" in cat:  # TMN/TMX 만 있는 행은 시간 칸이 아니다
            hours[key] = _hour_from(cat, key, ultra=False)
    for key, cat in ultra.items():
        if key[:8] not in wanted or key[8:] != f"{key[8:10]}00":
            continue
        ov = _hour_from(cat, key, ultra=True)
        old = hours.get(key)
        if old is not None:  # POP·SNO·부족한 값은 단기예보 값 유지
            ov.pop = old.pop
            ov.snow_cm = old.snow_cm
            ov.sky = ov.sky or old.sky
            ov.temp_c = ov.temp_c if ov.temp_c is not None else old.temp_c
        hours[key] = ov
    extremes: dict[str, dict[str, float | None]] = {d: {"TMN": None, "TMX": None} for d in wanted}
    for i in vilage_items:
        if i.get("fcstDate") in wanted and i.get("category") in ("TMN", "TMX"):
            extremes[i["fcstDate"]][i["category"]] = _num(i.get("fcstValue"))
    days: list[ForecastDay] = []
    for d in (today, tomorrow):
        day_hours = [h for k, h in sorted(hours.items()) if k[:8] == d]
        tmn, tmx = extremes[d]["TMN"], extremes[d]["TMX"]
        if d == today and daily:
            tmn = tmn if tmn is not None else daily.get("temp_min")
            tmx = tmx if tmx is not None else daily.get("temp_max")
        if tmn is None and tmx is None and not day_hours:
            continue
        temps = [h.temp_c for h in day_hours if h.temp_c is not None]
        if tmn is None and temps:
            tmn = min(temps)
        if tmx is None and temps:
            tmx = max(temps)
        days.append(
            ForecastDay(
                date=f"{d[:4]}-{d[4:6]}-{d[6:]}", temp_min=tmn, temp_max=tmx, hours=day_hours
            )
        )
    ok = any(d.hours for d in days)
    return KmaForecast(
        available=ok,
        reason=None if ok else "no_data",
        announced_at=announced.isoformat() if announced else None,
        fetched_at=now.isoformat(),
        days=days,
    )


# ---- 실제 제공자 -----------------------------------------------------------


class KmaApiProvider:
    """초단기실황은 매번, 초단기예보·단기예보는 발표시각이 바뀔 때만 호출한다(하루 약 200회).

    예보 두 종은 실패해도 실황만으로 카드를 낸다(이전 성공값 유지).
    """

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        nx: int,
        ny: int,
        timeout: float = 8,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._endpoint = endpoint.rstrip("/")
        # 포털은 '디코딩 키'(원문)·'인코딩 키'(%2B 등) 둘을 준다. httpx 가 한 번 더 인코딩하므로
        # 인코딩 키가 들어오면 먼저 풀어 이중 인코딩을 막는다.
        self._key = unquote(api_key) if "%" in api_key else api_key
        self._nx, self._ny = nx, ny
        self._timeout = timeout
        self._client = client or httpx.AsyncClient(timeout=timeout)
        self._memo: dict[str, Any] = {}
        self.on_call: Callable[[], None] | None = None  # 실제 HTTP 호출 1번마다(호출량 집계)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get(self, op: str, base: datetime, rows: int) -> list[dict]:
        """한 페이지(최대 rows 건)를 받고, totalCount 가 더 크면 다음 페이지도 받는다."""
        items: list[dict] = []
        page = 1
        while True:
            payload = await self._get_page(op, base, rows, page)
            items.extend(parse_items(payload))
            try:
                total = int(payload["response"]["body"]["totalCount"])
            except (KeyError, TypeError, ValueError):
                break
            if len(items) >= total or page >= 5:
                break
            page += 1
        return items

    async def _get_page(self, op: str, base: datetime, rows: int, page: int) -> Any:
        params = {
            "serviceKey": self._key, "dataType": "JSON", "pageNo": page, "numOfRows": rows,
            "base_date": date_str(base), "base_time": time_str(base),
            "nx": self._nx, "ny": self._ny,
        }  # fmt: skip
        if self.on_call is not None:
            self.on_call()
        try:
            resp = await self._client.get(f"{self._endpoint}/{op}", params=params)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:  # str(exc) 에 URL(키)이 들어 있어 쓰지 않는다
            raise KmaError(f"{op} HTTP {exc.response.status_code}") from None
        except httpx.HTTPError as exc:
            raise KmaError(f"{op} 요청 실패 {type(exc).__name__}") from None
        try:
            return resp.json()
        except ValueError:  # 키 오류 등은 XML 로 온다 (SERVICE_KEY_IS_NOT_REGISTERED_ERROR …)
            text = resp.text
            reason = "인증키 오류" if "SERVICE" in text and "KEY" in text else "JSON 아님"
            raise KmaError(f"{op} 응답 해석 실패({reason})") from None

    async def _memoized(self, name: str, base: datetime, fn):
        key = f"{name}:{base.isoformat()}"
        if key not in self._memo:
            self._memo = {k: v for k, v in self._memo.items() if not k.startswith(name + ":")}
            self._memo[key] = await fn()
        return self._memo[key]

    def forecast(self, now: datetime) -> KmaForecast | None:
        vilage = self._memo.get("last_vilage_items")
        if vilage is None:
            return None
        return build_forecast(
            vilage,
            self._memo.get("last_ultra_items", []),
            now,
            announced=self._memo.get("last_vilage_base"),
            daily=self._memo.get("last_daily"),
        )

    async def fetch(self, now: datetime) -> KmaSnapshot:
        now = now.astimezone(KST)
        nbase = ncst_base(now)
        ncst = parse_ncst(await self._get("getUltraSrtNcst", nbase, 20))

        async def _hourly():
            base = ultra_fcst_base(now)
            items = await self._get("getUltraSrtFcst", base, 100)
            self._memo["last_ultra_items"] = items
            return parse_ultra_fcst(items, now)

        async def _daily():
            base = vilage_base(now)
            items = await self._get("getVilageFcst", base, 1000)
            self._memo["last_vilage_items"] = items
            self._memo["last_vilage_base"] = base
            d = parse_vilage(items, now)
            if d["temp_min"] is None or d["temp_max"] is None:  # 늦은 발표분엔 TMN 이 빠질 수 있다
                dbase = daily_vilage_base(now)
                full = await self._memoized(
                    "daily",
                    dbase,
                    lambda: self._get("getVilageFcst", dbase, 1000),
                )
                extra = parse_vilage(full, now)
                d["temp_min"] = d["temp_min"] if d["temp_min"] is not None else extra["temp_min"]
                d["temp_max"] = d["temp_max"] if d["temp_max"] is not None else extra["temp_max"]
            return d

        hourly: list[HourlyForecast] = self._memo.get("last_hourly", [])
        daily: dict = self._memo.get("last_daily", {})
        try:
            hourly = await self._memoized("ultra", ultra_fcst_base(now), _hourly)
            self._memo["last_hourly"] = hourly
        except KmaError as exc:
            logger.warning("초단기예보 실패(이전 값 유지): %s", exc)
        try:
            daily = await self._memoized("vilage", vilage_base(now), _daily)
            self._memo["last_daily"] = daily
        except KmaError as exc:
            logger.warning("단기예보 실패(이전 값 유지): %s", exc)
        # 시간별 예보는 지난 시각을 걸러 낸다
        floor = now.strftime("%Y%m%d%H00")
        hourly = [h for h in hourly if _slot(h.time) >= floor]
        return build_snapshot(now, nbase, ncst, hourly, daily)


# ---- Mock ------------------------------------------------------------------


class MockKmaProvider:
    """오프라인·테스트용. 같은 시각 → 같은 값(겨울 흐린 날, 기온·체감 차가 보이도록)."""

    def __init__(self, temp_c: float = 3.0, wind_ms: float = 4.0, humidity: int = 55) -> None:
        self.temp_c, self.wind_ms, self.humidity = temp_c, wind_ms, humidity
        self.on_call: Callable[[], None] | None = None

    @classmethod
    def for_grid(cls, nx: int, ny: int) -> "MockKmaProvider":
        """격자별로 약간 다른 고정값. 강남(61,126)은 기본값 그대로."""
        k = ((nx - 61) * 3 + (ny - 126) * 7) % 13
        return cls(temp_c=3.0 + k * 0.5, wind_ms=4.0 + (k % 4) * 0.5, humidity=55 + k % 10)

    async def aclose(self) -> None:
        return None

    async def fetch(self, now: datetime) -> KmaSnapshot:
        if self.on_call is not None:  # 실제 호출은 없지만 실 API 의 한 번 수집(3회)과 같게 센다
            for _ in range(3):
                self.on_call()
        now = now.astimezone(KST)
        base = ncst_base(now)
        ncst = {
            "temp_c": self.temp_c, "rain_mm": 0.0, "precip": "NONE", "humidity": self.humidity,
            "wind_speed": self.wind_ms, "wind_dir_deg": 315,
        }  # fmt: skip
        hourly = [
            HourlyForecast(
                time=(base + timedelta(hours=i + 1)).isoformat(),
                sky="CLOUDY" if i < 3 else "PARTLY_CLOUDY",
                precip="NONE",
                temp_c=self.temp_c - i * 0.5,
            )
            for i in range(HOURLY_COUNT)
        ]
        daily = {"temp_min": self.temp_c - 4, "temp_max": self.temp_c + 4, "pop": 20}
        return build_snapshot(now, base, ncst, hourly, daily)

    def forecast(self, now: datetime) -> KmaForecast | None:
        now = now.astimezone(KST)
        start = now.replace(minute=0, second=0, microsecond=0)
        days: dict[str, list[ForecastHour]] = {}
        for i in range(48):
            t = start.replace(hour=0) + timedelta(hours=i)
            if t < start - timedelta(hours=1) and i < 24:
                continue
            h = t.hour
            rainy = t.date() > now.date() and 14 <= h <= 18
            days.setdefault(t.strftime("%Y-%m-%d"), []).append(
                ForecastHour(
                    time=t.isoformat(),
                    sky="CLOUDY" if rainy else ("CLEAR" if 9 <= h <= 15 else "PARTLY_CLOUDY"),
                    precip="RAIN" if rainy else "NONE",
                    temp_c=round(self.temp_c + 4 * math.sin((h - 9) / 24 * 2 * math.pi), 1),
                    pop=70 if rainy else 20,
                    rain_mm=2.0 if rainy else 0.0,
                    snow_cm=0.0,
                    humidity=self.humidity,
                    wind_speed=self.wind_ms + (h % 3),
                    wind_dir_deg=(h * 15) % 360,
                    src="ultra" if t < now + timedelta(hours=6) and i < 24 else "short",
                )
            )
        out = [
            ForecastDay(
                date=d,
                temp_min=min(h.temp_c for h in hs if h.temp_c is not None),
                temp_max=max(h.temp_c for h in hs if h.temp_c is not None),
                hours=hs,
            )
            for d, hs in days.items()
        ]
        return KmaForecast(
            available=True,
            announced_at=vilage_base(now).isoformat(),
            fetched_at=now.isoformat(),
            days=out,
        )


def build_kma_provider(
    settings: Settings, nx: int | None = None, ny: int | None = None
) -> KmaProvider | None:
    """nx·ny 를 주면 그 격자용, 없으면 설정의 강남 격자(KMA_NX·KMA_NY)."""
    nx = settings.KMA_NX if nx is None else nx
    ny = settings.KMA_NY if ny is None else ny
    mode = settings.KMA_PROVIDER
    key = settings.KMA_API_KEY.get_secret_value().strip()
    if mode == "mock":
        if settings.KMA_MOCK_TEMP is not None or settings.KMA_MOCK_WIND is not None:
            # 데모·테스트: 격자 구분 없이 같은 값(주지 않은 쪽은 기본값)
            return MockKmaProvider(
                3.0 if settings.KMA_MOCK_TEMP is None else settings.KMA_MOCK_TEMP,
                4.0 if settings.KMA_MOCK_WIND is None else settings.KMA_MOCK_WIND,
            )
        return MockKmaProvider.for_grid(nx, ny)
    if mode == "off" or (mode == "auto" and not key):
        return None
    if not key:
        raise ValueError("KMA_PROVIDER=real 이면 WEATHER_OPEN_API_KEY 가 필요합니다")
    return KmaApiProvider(settings.KMA_ENDPOINT, key, nx, ny, settings.KMA_TIMEOUT_SECONDS)

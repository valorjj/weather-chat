"""기상청 수집 서비스: 주기 갱신 + 지수 백오프 + Redis 캐시. 마지막 성공값은 메모리에도 둔다."""

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime

from app.kma.models import KmaForecast, KmaSnapshot
from app.kma.provider import KmaError, KmaProvider

logger = logging.getLogger(__name__)
CACHE_KEY = "kma:latest"
FORECAST_CACHE_KEY = "kma:forecast"
CACHE_TTL = 6 * 3600  # 장애가 길어도 오래된 값은 stale 표시와 함께 몇 시간만 보여 준다
_UNIT_TXT = {
    "NONE": "강수 없음", "RAIN": "비", "RAIN_SNOW": "비/눈", "SNOW": "눈", "SHOWER": "소나기",
    "DRIZZLE": "빗방울", "DRIZZLE_SNOW": "빗방울눈날림", "SNOW_FLURRY": "눈날림",
}  # fmt: skip
_SKY_TXT = {"CLEAR": "맑음", "PARTLY_CLOUDY": "구름많음", "CLOUDY": "흐림"}


def kma_summary(s: KmaSnapshot) -> str:
    """vLLM 프롬프트용 한 줄 요약(숫자·고정 단어만, 외부 문자열 없음)."""
    parts = []
    if s.temp_c is not None:
        parts.append(f"기온 {s.temp_c:g}도")
    if s.feels_like_c is not None:
        parts.append(f"체감 {s.feels_like_c:g}도")
    if s.sky:
        parts.append(_SKY_TXT[s.sky])
    parts.append(_UNIT_TXT[s.precip])
    if s.rain_mm:
        parts.append(f"1시간 강수 {s.rain_mm:g}mm")
    if s.wind_speed is not None:
        parts.append(f"{s.wind_dir_label or '바람'} {s.wind_speed:g}m/s")
    if s.humidity is not None:
        parts.append(f"습도 {s.humidity}%")
    return "기상청 강남구 실황: " + ", ".join(parts)


class KmaService:
    def __init__(
        self,
        provider: KmaProvider,
        store,
        *,
        interval: float,
        max_backoff: float,
        stale_seconds: int,
        clock: Callable[[], int] = lambda: int(time.time()),
    ) -> None:
        self._provider = provider
        self._store = store
        self._interval = interval
        self._max_backoff = max_backoff
        self._stale = stale_seconds
        self._clock = clock
        self._latest: KmaSnapshot | None = None
        self._fetched_epoch: int | None = None
        self._forecast: KmaForecast | None = None
        self._task: asyncio.Task | None = None
        self.failures = 0
        self.on_update: Callable[[], object] | None = None

    # ---- 읽기 -----------------------------------------------------------
    def current(self) -> KmaSnapshot | None:
        """stale 여부를 지금 시각으로 계산해 돌려준다. 데이터가 없으면 None."""
        if self._latest is None or self._fetched_epoch is None:
            return None
        stale = self._clock() - self._fetched_epoch > self._stale
        return self._latest.model_copy(update={"stale": stale})

    def forecast_current(self) -> KmaForecast:
        """시간대별 예보(오늘·내일). 없으면 available=False + reason, 오래됐으면 stale."""
        f = self._forecast
        if f is None or not f.available:
            return KmaForecast(reason="no_data" if f is not None else "pending")
        stale = self._fetched_epoch is None or self._clock() - self._fetched_epoch > self._stale
        return f.model_copy(update={"stale": stale})

    def summary(self) -> str | None:
        s = self.current()
        return None if s is None or s.stale else kma_summary(s)

    # ---- 갱신 -----------------------------------------------------------
    async def load_cache(self) -> None:
        """재시작 직후 Redis 에 남은 값으로 시작한다."""
        try:
            raw = await self._store.cache_get(CACHE_KEY)
            if raw:
                snap = KmaSnapshot.model_validate_json(raw)
                self._latest = snap
                self._fetched_epoch = int(datetime.fromisoformat(snap.fetched_at).timestamp())
            raw = await self._store.cache_get(FORECAST_CACHE_KEY)
            if raw:
                self._forecast = KmaForecast.model_validate_json(raw)
        except Exception:
            logger.warning("기상청 캐시 읽기 실패(무시)")

    async def refresh_once(self) -> bool:
        now = datetime.fromtimestamp(self._clock(), UTC)
        try:
            snap = await self._provider.fetch(now)
        except KmaError as exc:
            self.failures += 1
            logger.warning("기상청 수집 실패(%d회 연속): %s", self.failures, exc)
            return False
        except Exception as exc:  # 예상 밖 오류도 서버를 죽이지 않는다. 메시지는 쓰지 않는다.
            self.failures += 1
            logger.warning("기상청 수집 예외(%d회 연속): %s", self.failures, type(exc).__name__)
            return False
        self.failures = 0
        self._latest, self._fetched_epoch = snap, self._clock()
        fc = None
        build = getattr(self._provider, "forecast", None)
        if build is not None:
            try:
                fc = build(now)
            except Exception as exc:  # 예보 정규화 실패가 실황 갱신을 막지 않는다
                logger.warning("시간대별 예보 정규화 실패(이전 값 유지): %s", type(exc).__name__)
        if fc is not None and fc.available:
            self._forecast = fc
        try:
            await self._store.cache_set(CACHE_KEY, snap.model_dump_json(), CACHE_TTL)
            if fc is not None and fc.available:
                await self._store.cache_set(FORECAST_CACHE_KEY, fc.model_dump_json(), CACHE_TTL)
        except Exception:
            logger.warning("기상청 캐시 쓰기 실패(무시)")
        return True

    def next_delay(self) -> float:
        if self.failures == 0:
            return self._interval
        return min(self._interval * (2**self.failures), self._max_backoff)

    async def _loop(self) -> None:
        while True:
            await self.refresh_once()
            await asyncio.sleep(self.next_delay())

    def start(self) -> None:
        self._task = asyncio.create_task(self._loop())

    async def aclose(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        closer = getattr(self._provider, "aclose", None)
        if closer is not None:
            await closer()

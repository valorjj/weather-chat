"""기상청 다중 격자 허브 (ADR-089, docs/10-regions.md §2.3).

격자 (nx,ny)마다 KmaService 하나를 두고(같은 격자를 쓰는 지역은 공유), 필요할 때만 수집한다.
- 강남 격자는 늘 수집. 다른 격자는 최근 활동(touch) 후 KMA_ACTIVE_WINDOW_SECONDS 안일 때만.
- 하루 호출 상한(KMA_DAILY_CALL_BUDGET): 80% 넘으면 비강남 주기 2배, 상한이면 비강남 중지.
"""

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from app.config import Settings
from app.kma.models import KmaForecast, KmaSnapshot
from app.kma.provider import KmaProvider, build_kma_provider
from app.kma.service import CACHE_TTL, KmaService
from app.kma.times import KST
from app.regions import DEFAULT_REGION_CODE, all_regions, get_region

logger = logging.getLogger(__name__)
TICK_SECONDS = 30.0
SLOW_RATIO = 0.8
CALLS_KEY_PREFIX = "kma:calls:"
CALLS_TTL = 2 * 86400

Grid = tuple[int, int]


def cache_keys(grid: Grid) -> tuple[str, str]:
    nx, ny = grid
    return f"kma:{nx}_{ny}:latest", f"kma:{nx}_{ny}:forecast"


@dataclass
class _GridState:
    grid: Grid
    service: KmaService
    last_touch: int | None = None
    next_due: int | None = None  # None = 바로 수집
    loaded: bool = False
    load_task: asyncio.Task | None = field(default=None, repr=False)
    sig: tuple | None = None  # 마지막으로 알린 실황 서명(on_update 중복 방지)


class KmaHub:
    def __init__(
        self,
        provider_factory: Callable[[int, int], KmaProvider | None],
        store,
        *,
        home_grid: Grid,
        interval: float,
        max_backoff: float,
        stale_seconds: int,
        daily_budget: int = 8000,
        active_window: int = 1800,
        concurrency: int = 2,
        clock: Callable[[], int] = lambda: int(time.time()),
        on_update: Callable[[Grid], object] | None = None,
    ) -> None:
        self._on_update = on_update  # 격자 실황이 처음 생기거나 바뀌면 부른다(ADR-104)
        self._notify_tasks: set[asyncio.Task] = set()
        self._factory = provider_factory
        self._store = store
        self._home = home_grid
        self._interval = interval
        self._max_backoff = max_backoff
        self._stale = stale_seconds
        self._budget = daily_budget
        self._window = active_window
        self._sem = asyncio.Semaphore(max(1, concurrency))
        self._clock = clock
        self._grids: dict[Grid, _GridState] = {}
        self._task: asyncio.Task | None = None
        self._wake = asyncio.Event()
        self._calls = 0
        self._calls_date = self._today()
        self._calls_loaded = False

    # ---- 격자 ----------------------------------------------------------
    def _grid_of(self, region_code: str) -> Grid | None:
        if region_code == DEFAULT_REGION_CODE:
            return self._home
        r = get_region(region_code)
        return (r.nx, r.ny) if r is not None else None

    def regions_of(self, grid: Grid) -> list[str]:
        """그 격자를 쓰는 지역 코드들(강남은 home 격자 규칙을 따른다)."""
        return [r.code for r in all_regions() if self._grid_of(r.code) == grid]

    def _state(self, grid: Grid) -> _GridState | None:
        st = self._grids.get(grid)
        if st is not None:
            return st
        provider = self._factory(*grid)
        if provider is None:
            return None
        if hasattr(provider, "on_call"):
            provider.on_call = self._count_call
        latest, forecast = cache_keys(grid)
        svc = KmaService(
            provider,
            self._store,
            interval=self._interval,
            max_backoff=self._max_backoff,
            stale_seconds=self._stale,
            clock=self._clock,
            cache_key=latest,
            forecast_cache_key=forecast,
        )
        st = self._grids[grid] = _GridState(grid, svc)
        return st

    def _is_active(self, st: _GridState, now: int) -> bool:
        if st.grid == self._home:
            return True
        return st.last_touch is not None and now - st.last_touch <= self._window

    async def _ensure_loaded(self, st: _GridState) -> None:
        if st.load_task is not None:
            await st.load_task
        if not st.loaded:
            st.loaded = True
            await st.service.load_cache()
            self._check_update(st)

    # ---- 읽기 ----------------------------------------------------------
    def current(self, region_code: str) -> KmaSnapshot | None:
        g = self._grid_of(region_code)
        st = self._grids.get(g) if g else None
        return st.service.current() if st else None

    def forecast_current(self, region_code: str) -> KmaForecast:
        g = self._grid_of(region_code)
        if g is None:
            return KmaForecast(reason="unknown_region")
        st = self._grids.get(g)
        if st is None:
            return KmaForecast(reason="pending")
        return st.service.forecast_current()

    # ---- 활동 알림 -----------------------------------------------------
    def touch(self, region_code: str) -> None:
        """사람이 있거나 제보가 온 지역. 처음이면(또는 한참 쉬었다면) 바로 수집하게 깨운다."""
        g = self._grid_of(region_code)
        if g is None:
            return
        st = self._state(g)
        if st is None:
            return
        now = self._clock()
        was_active = self._is_active(st, now)
        st.last_touch = now
        if not st.loaded and st.load_task is None:  # 캐시가 있으면 수집 전에도 먼저 보여 준다
            with contextlib.suppress(RuntimeError):  # 이벤트 루프 밖이면 첫 수집 때 읽는다
                st.load_task = asyncio.get_running_loop().create_task(self._load_once(st))
        if not was_active:
            st.next_due = None
            self._wake.set()

    async def _load_once(self, st: _GridState) -> None:
        if not st.loaded:
            st.loaded = True
            await st.service.load_cache()
            self._check_update(st)

    def _check_update(self, st: _GridState) -> None:
        """실황 서명(관측시각·기온·하늘·강수·stale)이 바뀌어 값이 생겼으면 on_update 를 부른다."""
        cur = st.service.current()
        sig = (cur.observed_at, cur.temp_c, cur.sky, cur.precip, cur.stale) if cur else None
        if sig == st.sig:
            return
        st.sig = sig
        if sig is None or self._on_update is None:
            return
        try:
            result = self._on_update(st.grid)
        except Exception as exc:  # 콜백 오류는 수집을 깨지 않는다(본문·키 로그 금지)
            logger.warning("기상청 on_update 예외: %s", type(exc).__name__)
            return
        if asyncio.iscoroutine(result):
            task = asyncio.ensure_future(self._run_notify(result))
            self._notify_tasks.add(task)
            task.add_done_callback(self._notify_tasks.discard)

    @staticmethod
    async def _run_notify(coro) -> None:
        try:
            await coro
        except Exception as exc:
            logger.warning("기상청 on_update 예외: %s", type(exc).__name__)

    # ---- 호출량 --------------------------------------------------------
    def _today(self) -> str:
        return datetime.fromtimestamp(self._clock(), KST).strftime("%Y%m%d")

    def _count_call(self) -> None:
        self._roll_day()
        self._calls += 1

    def _roll_day(self) -> None:
        today = self._today()
        if today != self._calls_date:
            self._calls_date, self._calls, self._calls_loaded = today, 0, False

    async def _load_calls(self) -> None:
        self._roll_day()
        if self._calls_loaded:
            return
        self._calls_loaded = True
        try:
            raw = await self._store.cache_get(CALLS_KEY_PREFIX + self._calls_date)
            if raw:
                self._calls = max(self._calls, int(raw))
        except Exception:
            logger.warning("기상청 호출 카운터 읽기 실패(무시)")

    async def _save_calls(self) -> None:
        try:
            key = CALLS_KEY_PREFIX + self._calls_date
            await self._store.cache_set(key, str(self._calls), CALLS_TTL)
        except Exception:
            logger.warning("기상청 호출 카운터 쓰기 실패(무시)")

    @property
    def calls_today(self) -> int:
        self._roll_day()
        return self._calls

    @property
    def budget_mode(self) -> str:
        """normal | slow(80% 초과) | stopped(상한 도달)."""
        used = self.calls_today
        if self._budget > 0 and used >= self._budget:
            return "stopped"
        if self._budget > 0 and used > self._budget * SLOW_RATIO:
            return "slow"
        return "normal"

    # ---- 수집 ----------------------------------------------------------
    async def load_cache(self) -> None:
        """기동 직후: 옛 단일 키를 강남 키로 옮기고, 강남 캐시·호출 카운터를 읽는다."""
        await self._load_calls()
        latest, forecast = cache_keys(self._home)
        try:
            for old, new in (("kma:latest", latest), ("kma:forecast", forecast)):
                if await self._store.cache_get(new) is None:
                    raw = await self._store.cache_get(old)
                    if raw:
                        await self._store.cache_set(new, raw, CACHE_TTL)
        except Exception:
            logger.warning("기상청 옛 캐시 키 이전 실패(무시)")
        st = self._state(self._home)
        if st is not None:
            await self._ensure_loaded(st)

    def _delay(self, st: _GridState) -> float:
        if st.service.failures:
            return min(self._interval * (2**st.service.failures), self._max_backoff)
        slow = st.grid != self._home and self.budget_mode == "slow"
        return self._interval * (2 if slow else 1)

    async def _refresh(self, st: _GridState) -> None:
        async with self._sem:
            await self._ensure_loaded(st)
            await st.service.refresh_once()
        self._check_update(st)
        st.next_due = self._clock() + int(self._delay(st))

    async def tick(self) -> int:
        """지금 수집할 격자를 모두 수집한다(동시 KMA_MAX_CONCURRENCY). 수집한 격자 수를 돌려준다."""
        await self._load_calls()
        self._state(self._home)
        now = self._clock()
        mode = self.budget_mode
        due = [
            st
            for st in list(self._grids.values())
            if self._is_active(st, now)
            and not (st.grid != self._home and mode == "stopped")
            and (st.next_due is None or now >= st.next_due)
        ]
        if due:
            await asyncio.gather(*(self._refresh(st) for st in due))
            await self._save_calls()
        return len(due)

    async def _loop(self) -> None:
        while True:
            try:
                await self.tick()
            except Exception as exc:  # 한 번의 오류가 수집 루프를 멈추지 않는다
                logger.warning("기상청 허브 tick 예외: %s", type(exc).__name__)
            self._wake.clear()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), TICK_SECONDS)

    def start(self) -> None:
        self._state(self._home)
        self._task = asyncio.create_task(self._loop())

    async def aclose(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        for t in list(self._notify_tasks):
            t.cancel()
        for st in self._grids.values():
            if st.load_task is not None and not st.load_task.done():
                st.load_task.cancel()
            await st.service.aclose()


def build_kma_hub(
    settings: Settings,
    store,
    clock: Callable[[], int] | None = None,
    on_update: Callable[[Grid], object] | None = None,
) -> KmaHub | None:
    """KMA_PROVIDER 가 꺼져 있거나 키가 없으면 None (기존 build_kma_provider 규칙 그대로)."""
    mode = settings.KMA_PROVIDER
    key = settings.KMA_API_KEY.get_secret_value().strip()
    if mode == "off" or (mode == "auto" and not key):
        return None
    if mode == "real" and not key:
        raise ValueError("KMA_PROVIDER=real 이면 WEATHER_OPEN_API_KEY 가 필요합니다")

    def factory(nx: int, ny: int) -> KmaProvider | None:
        return build_kma_provider(settings, nx, ny)

    kwargs: dict = {"clock": clock} if clock is not None else {}
    if on_update is not None:
        kwargs["on_update"] = on_update
    return KmaHub(
        factory,
        store,
        home_grid=(settings.KMA_NX, settings.KMA_NY),
        interval=settings.KMA_REFRESH_SECONDS,
        max_backoff=settings.KMA_MAX_BACKOFF_SECONDS,
        stale_seconds=settings.KMA_STALE_SECONDS,
        daily_budget=settings.KMA_DAILY_CALL_BUDGET,
        active_window=settings.KMA_ACTIVE_WINDOW_SECONDS,
        concurrency=settings.KMA_MAX_CONCURRENCY,
        **kwargs,
    )

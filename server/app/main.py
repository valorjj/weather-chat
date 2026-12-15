import asyncio
import contextlib
import logging
import re
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

from app.aggregator import build_board_snapshot
from app.api import board, collection, diary, feedback, health, invite, kma, places, reports
from app.config import Settings
from app.harness.providers import build_provider
from app.invite import InviteRegistry
from app.kma import build_kma_hub
from app.metrics import start_metrics_server
from app.moderation.filter import is_allowed
from app.nickname import NicknameTagger, load_or_create_secret
from app.notes import NoteService
from app.regions import DEFAULT_PLACE_ID, all_places, get_place
from app.reportjobs import JobQueue, run_event_listener
from app.room import ws as room_ws
from app.room.broadcaster import NullBroadcaster
from app.room.hub import INVITE_TEMPLATE, RoomHub, load_template_maps
from app.static import mount_client
from app.store import (
    CollectionRepo,
    FeedbackRepo,
    NotesRepo,
    SqliteReportRepo,
    build_realtime_store,
)

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
LOG_DATEFMT = "%Y-%m-%d %H:%M:%S"


def _setup_log_timestamps() -> None:
    """모든 로그 줄 앞에 시각(서버 현지 시각)을 붙인다.

    uvicorn 핸들러는 형식만 바꾸고, 핸들러가 없는 앱 로거(app.*)는 루트에
    stderr 핸들러를 하나 단다. 여러 번 불러도 한 번만 붙는다.
    """
    fmt = logging.Formatter(LOG_FORMAT, LOG_DATEFMT)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        for h in logging.getLogger(name).handlers:
            h.setFormatter(fmt)
    root = logging.getLogger()
    if not any(getattr(h, "_wc_ts", False) for h in root.handlers):
        h = logging.StreamHandler()
        h.setFormatter(fmt)
        h._wc_ts = True  # type: ignore[attr-defined]
        root.addHandler(h)
        if root.level > logging.INFO or root.level == logging.NOTSET:
            root.setLevel(logging.INFO)


async def _board_refresh_loop(hub: RoomHub, interval: float) -> None:
    while True:
        await asyncio.sleep(interval)
        try:
            await hub.refresh_boards()
            hub.reap()
        except Exception:
            logger.exception("현황판 주기 갱신 실패")


async def _note_sweep_loop(hub: RoomHub, interval: float) -> None:
    """만료된 쪽지 정리·알림(ADR-168)."""
    while True:
        await asyncio.sleep(interval)
        try:
            await hub.sweep_notes()
        except Exception:
            logger.exception("쪽지 주기 정리 실패")


async def _invite_sweep_loop(registry: InviteRegistry, interval: float) -> None:
    """초대 방 만료 알림·종료(ADR-151)."""
    while True:
        await asyncio.sleep(interval)
        try:
            await registry.sweep()
        except Exception:
            logger.exception("초대 방 주기 정리 실패")


class _RedactInviteToken(logging.Filter):
    """uvicorn 접근 로그의 `?invite=토큰` 값을 지운다(ADR-152). 링크가 서버 로그에 남지 않게."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                _INVITE_QS.sub(r"\1<redacted>", a) if isinstance(a, str) else a for a in record.args
            )
        return True


_INVITE_QS = re.compile(r"([?&]invite=)[^&\s\"]*")


PURGE_INTERVAL_SECONDS = 3600


async def purge_expired_reports(app: FastAPI, retention_days: int) -> int:
    """보관 기간(ADR-026)이 지난 제보를 삭제한다. 0 이하면 안 함. 본문은 로그 금지."""
    if retention_days <= 0:
        return 0
    cutoff = app.state.clock() - retention_days * 86400
    deleted = await app.state.repo.delete_older_than(cutoff)
    if deleted:
        logger.info("보관 기간 지난 제보 %d건 삭제", deleted)
    return deleted


async def _purge_loop(app: FastAPI, retention_days: int, interval: float) -> None:
    while True:
        try:
            await purge_expired_reports(app, retention_days)
        except Exception:
            logger.exception("제보 보관 기간 정리 실패")
        await asyncio.sleep(interval)


def create_app(
    settings: Settings | None = None,
    *,
    room_clock_ms=None,
    room_seed: int | None = None,
) -> FastAPI:
    """room_clock_ms·room_seed 는 테스트용 주입값. BOARD_REFRESH_SECONDS=0 이면 주기 작업을 끈다."""
    settings = settings or Settings()
    _setup_log_timestamps()
    access_log = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _RedactInviteToken) for f in access_log.filters):
        access_log.addFilter(_RedactInviteToken())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.repo = SqliteReportRepo(settings.SQLITE_PATH)
        app.state.feedback_repo = FeedbackRepo(settings.SQLITE_PATH)
        app.state.collection_repo = CollectionRepo(settings.SQLITE_PATH)
        app.state.notes_repo = NotesRepo(settings.SQLITE_PATH)
        app.state.store = build_realtime_store(settings)
        app.state.provider = build_provider(settings)
        app.state.jobs = JobQueue(app.state.store.redis, settings)  # 제보 큐(ADR-175)
        stop_metrics = start_metrics_server(settings.METRICS_PORT, settings.METRICS_HOST)
        tag_secret = load_or_create_secret(
            settings.NICKNAME_TAG_SECRET, settings.NICKNAME_TAG_SECRET_PATH
        )
        app.state.tagger = NicknameTagger(tag_secret)
        app.state.feedback = feedback.FeedbackGuard(settings, tag_secret)
        app.state.collection = collection.CollectionService(
            settings, app.state.collection_repo, tag_secret
        )
        app.state.notes = NoteService(
            settings, app.state.notes_repo, tag_secret, lambda: app.state.clock()
        )
        # 규칙 위반 맵은 여기서 시작 실패
        keys = {(p.template, p.variant) for p in all_places()} | {(INVITE_TEMPLATE, 0)}
        tilemaps = load_template_maps(keys, settings)
        try:  # 지역화 이전 Redis 키를 강남 키로 1회 이전(새 키가 있으면 건너뜀)
            moved = await app.state.store.migrate_legacy_keys()
            if moved:
                logger.info("옛 Redis 키 %d개를 강남 키로 이전", moved)
        except Exception:  # Redis 가 아직 없어도 서버는 뜬다
            logger.exception("옛 Redis 키 이전 실패")

        async def on_kma_update(grid) -> None:
            """기상청 실황이 처음 생기거나 바뀌면 그 격자를 쓰는 지역의 현황판을 바로 갱신한다."""
            hub_ = getattr(app.state, "hub", None)  # RoomHub 는 KmaHub 보다 늦게 만들어진다
            kma_ = app.state.kma
            if hub_ is None or kma_ is None:
                return
            for region in kma_.regions_of(grid):
                await hub_.refresh_region(region)

        kma = build_kma_hub(
            settings, app.state.store, clock=lambda: app.state.clock(), on_update=on_kma_update
        )
        if kma is not None:
            await kma.load_cache()
            if settings.KMA_REFRESH_SECONDS > 0:
                kma.start()
        app.state.kma = kma

        async def board_for(region: str) -> dict:
            snap = await build_board_snapshot(
                app.state.store,
                app.state.repo,
                settings,
                app.state.clock(),
                app.state.kma_for(region),
                region,
            )
            return snap.model_dump()

        hub = RoomHub(
            tilemaps=tilemaps,
            settings=settings,
            board_for=board_for,
            chat_filter=is_allowed,
            clock_ms=room_clock_ms,
            seed=room_seed,
            on_activity=app.state.touch_region,
            notes=app.state.notes,
        )
        app.state.hub = hub
        app.state.room = hub.room_for(get_place(DEFAULT_PLACE_ID))  # 강남 광장(항상 유지)
        if isinstance(app.state.broadcaster, NullBroadcaster):  # 테스트가 주입한 것은 유지
            app.state.broadcaster = hub
        app.state.invites = InviteRegistry(settings, hub, clock=lambda: app.state.clock())
        note_task = None
        if settings.NOTE_SWEEP_SECONDS > 0:
            note_task = asyncio.create_task(_note_sweep_loop(hub, settings.NOTE_SWEEP_SECONDS))
        invite_task = None
        if settings.INVITE_SWEEP_SECONDS > 0:
            invite_task = asyncio.create_task(
                _invite_sweep_loop(app.state.invites, settings.INVITE_SWEEP_SECONDS)
            )
        refresh_task = None
        if settings.BOARD_REFRESH_SECONDS > 0:  # 방의 기준값은 첫 입장 때 정해진다
            refresh_task = asyncio.create_task(
                _board_refresh_loop(hub, settings.BOARD_REFRESH_SECONDS)
            )
        purge_task = None
        if settings.REPORT_RETENTION_DAYS > 0:  # 기동 시 1회 + 1시간마다
            purge_task = asyncio.create_task(
                _purge_loop(app, settings.REPORT_RETENTION_DAYS, PURGE_INTERVAL_SECONDS)
            )

        async def on_report_event(event: dict) -> None:
            await reports.handle_result_event(app.state, event)

        events_task = asyncio.create_task(
            run_event_listener(app.state.store.redis, on_report_event)
        )
        try:
            yield
        finally:
            events_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await events_task
            if note_task is not None:
                note_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await note_task
            if invite_task is not None:
                invite_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await invite_task
            if purge_task is not None:
                purge_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await purge_task
            if refresh_task is not None:
                refresh_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await refresh_task
            if kma is not None:
                await kma.aclose()
            await app.state.store.aclose()
            if stop_metrics is not None:
                stop_metrics()
            closer = getattr(app.state.provider, "aclose", None)
            if closer is not None:
                await closer()
            app.state.feedback_repo.close()
            app.state.collection_repo.close()
            app.state.notes_repo.close()
            app.state.repo.close()

    app = FastAPI(title="weather-chat", lifespan=lifespan)
    app.state.settings = settings
    app.state.kma = None  # lifespan 에서 KmaHub 로 교체(비활성이면 None)
    app.state.broadcaster = NullBroadcaster()  # lifespan 에서 room manager 로 교체
    app.state.clock = lambda: int(time.time())  # 테스트에서 고정 시계로 교체

    def kma_for(region_code: str):
        """지역의 기상청 실황(KmaHub, ADR-090). 꺼져 있거나 아직 수집 전이면 None."""
        hub = app.state.kma
        return hub.current(region_code) if hub is not None else None

    def touch_region(region_code: str) -> None:
        """사람이 들어왔거나 제보가 온 지역의 격자를 수집 대상으로 깨운다."""
        hub = app.state.kma
        if hub is not None:
            hub.touch(region_code)

    app.state.kma_for = kma_for
    app.state.touch_region = touch_region
    # /api/places(역 424곳, 250KB)를 gzip(23KB)으로. 이미지·오디오 제외, WebSocket 통과
    app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)
    app.include_router(health.router)
    app.include_router(reports.router)
    app.include_router(board.router)
    app.include_router(feedback.router)
    app.include_router(places.router)
    app.include_router(invite.router)
    app.include_router(diary.router)
    app.include_router(collection.router)
    app.include_router(kma.router)
    app.include_router(room_ws.router)
    mount_client(app, settings.CLIENT_DIST_PATH)  # 마지막: API·WS 라우트가 우선
    return app


app = create_app()

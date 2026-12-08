import time
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import board, health, reports
from app.config import Settings
from app.harness.providers import build_provider
from app.room.broadcaster import NullBroadcaster
from app.store import SqliteReportRepo, build_realtime_store


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.repo = SqliteReportRepo(settings.SQLITE_PATH)
        app.state.store = build_realtime_store(settings)
        app.state.provider = build_provider(settings)
        try:
            yield
        finally:
            await app.state.store.aclose()
            closer = getattr(app.state.provider, "aclose", None)
            if closer is not None:
                await closer()
            app.state.repo.close()

    app = FastAPI(title="weather-chat", lifespan=lifespan)
    app.state.settings = settings
    app.state.broadcaster = NullBroadcaster()  # T5가 room manager 로 교체
    app.state.clock = lambda: int(time.time())  # 테스트에서 고정 시계로 교체
    app.include_router(health.router)
    app.include_router(reports.router)
    app.include_router(board.router)
    return app


app = create_app()

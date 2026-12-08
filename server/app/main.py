from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.config import Settings
from app.room.broadcaster import NullBroadcaster


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # T4·T5가 이곳에서 repo/store/provider/room manager 를 만들어 app.state 에 연결한다.
        yield

    app = FastAPI(title="weather-chat", lifespan=lifespan)
    app.state.settings = settings
    app.state.broadcaster = NullBroadcaster()
    app.include_router(health.router)
    return app


app = create_app()

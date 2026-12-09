"""빌드된 클라이언트(client/dist) 정적 서빙 (docs/02-architecture.md §4).

- `/api/*`, `/ws/room` 라우트가 먼저 등록되므로 항상 우선한다. 그 외 경로만 여기서 처리한다.
- 캐시: 해시가 붙은 번들(`/assets/index-<hash>.js|css`)은 1년 immutable, `index.html` 은 no-cache,
  해시 없는 public 에셋(`/assets/tiles/…`, 맵 JSON 등)은 5분(에셋 교체 ADR-012 가 바로 반영되도록).
"""

import logging
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, PlainTextResponse
from starlette.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

HASHED_BUNDLE = re.compile(r"^assets/[^/]+-[A-Za-z0-9_-]{8,}\.[A-Za-z0-9]+$")
CACHE_IMMUTABLE = "public, max-age=31536000, immutable"
CACHE_NO_CACHE = "no-cache"
CACHE_SHORT = "public, max-age=300"
NOT_BUILT_MESSAGE = (
    "클라이언트가 빌드되지 않았습니다. "
    "`cd client && npm run build` 를 실행한 뒤 서버를 다시 시작하세요."
)


def cache_control_for(path: str) -> str:
    path = path.lstrip("/")
    if path in ("", ".", "index.html", "about.html"):
        return CACHE_NO_CACHE
    if HASHED_BUNDLE.match(path):
        return CACHE_IMMUTABLE
    return CACHE_SHORT


class ClientStaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            response.headers["Cache-Control"] = cache_control_for(path)
        return response


def mount_client(app: FastAPI, dist_path: Path) -> bool:
    """dist 가 있으면 `/` 에 마운트. 없으면 경고만 남기고 안내 404 를 돌려준다."""
    if (dist_path / "index.html").is_file():
        about = dist_path / "about.html"
        if about.is_file():
            # 구조 소개 페이지(ADR-039): `/about` → about.html. 캐시는 index.html 과 같이 no-cache.
            async def _about() -> FileResponse:
                return FileResponse(about, headers={"Cache-Control": CACHE_NO_CACHE})

            for route in ("/about", "/about/"):
                app.add_api_route(route, _about, include_in_schema=False, methods=["GET", "HEAD"])
        # 디렉터리 목록은 없고(html=True 는 index.html 만 제공), StaticFiles 가 경로 탈출을 막는다.
        app.mount("/", ClientStaticFiles(directory=dist_path, html=True), name="client")
        return True
    logger.warning("클라이언트 dist 를 찾을 수 없습니다: %s (`npm run build` 필요)", dist_path)

    @app.get("/", include_in_schema=False)
    async def _not_built() -> PlainTextResponse:
        return PlainTextResponse(NOT_BUILT_MESSAGE, status_code=404)

    return False

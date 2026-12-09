"""헬스체크. vLLM 상태는 `GET {base_url}/models`를 짧게 확인하고 30초 캐시한다.

HTTP 상태는 LLM 이 죽어도 200(사이트 자체는 동작). 외부 감시는 본문 키워드(`"llm":"down"`,
`"status":"degraded"`)로 LLM 장애를 구분한다. 내부 주소·모델명은 응답에 싣지 않는다.
"""

import asyncio
import logging

import httpx
from fastapi import APIRouter, Request

logger = logging.getLogger(__name__)

router = APIRouter()

LLM_CHECK_TIMEOUT_SECONDS = 2.0
LLM_CACHE_SECONDS = 30


async def probe_vllm(base_url: str, timeout: float = LLM_CHECK_TIMEOUT_SECONDS) -> bool:
    """vLLM `/models` 가 2xx 로 응답하면 True. 어떤 예외든 False (주소는 로그에도 남기지 않음)."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(base_url.rstrip("/") + "/models")
        return resp.is_success
    except Exception as exc:
        logger.warning("vLLM 헬스 확인 실패: %s", type(exc).__name__)
        return False


async def _llm_status(request: Request) -> str:
    settings = request.app.state.settings
    if settings.LLM_PROVIDER != "vllm":
        return "mock"
    state = request.app.state
    now = state.clock()
    cached = getattr(state, "llm_health", None)
    if cached is not None and now - cached[0] < LLM_CACHE_SECONDS:
        return cached[1]
    lock = getattr(state, "llm_health_lock", None)
    if lock is None:
        lock = state.llm_health_lock = asyncio.Lock()
    async with lock:  # 동시 호출이 몰려도 vLLM 확인은 1번
        cached = getattr(state, "llm_health", None)
        if cached is not None and now - cached[0] < LLM_CACHE_SECONDS:
            return cached[1]
        ok = await probe_vllm(settings.VLLM_BASE_URL)
        status = "ok" if ok else "down"
        state.llm_health = (state.clock(), status)
        return status


@router.get("/api/health")
async def health(request: Request) -> dict:
    llm = await _llm_status(request)
    return {
        "status": "degraded" if llm == "down" else "ok",
        "llm_provider": request.app.state.settings.LLM_PROVIDER,
        "llm": llm,
    }

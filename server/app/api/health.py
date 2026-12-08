from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/api/health")
async def health(request: Request) -> dict:
    return {"status": "ok", "llm_provider": request.app.state.settings.LLM_PROVIDER}

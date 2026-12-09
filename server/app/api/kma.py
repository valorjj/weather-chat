from fastapi import APIRouter, Request, Response

from app.kma.models import KmaForecast

router = APIRouter()


@router.get("/api/kma/forecast")
async def get_kma_forecast(request: Request, response: Response) -> KmaForecast:
    """오늘·내일 시간대별 예보(캐시된 결과). 비활성·수집 전이면 available=false + reason."""
    kma = request.app.state.kma
    response.headers["Cache-Control"] = "public, max-age=60"
    if kma is None:
        return KmaForecast(reason="disabled")
    return kma.forecast_current()

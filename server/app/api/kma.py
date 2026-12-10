from fastapi import APIRouter, HTTPException, Request, Response

from app.kma.hub import KmaHub
from app.kma.models import KmaForecast
from app.regions import DEFAULT_REGION_CODE, get_region

router = APIRouter()


@router.get("/api/kma/forecast")
async def get_kma_forecast(
    request: Request, response: Response, region: str = DEFAULT_REGION_CODE
) -> KmaForecast:
    """오늘·내일 시간대별 예보(캐시된 결과). region 생략=강남. 모르는 지역은 422."""
    if get_region(region) is None:
        raise HTTPException(status_code=422, detail="unknown region")
    kma = request.app.state.kma
    if kma is None:
        result = KmaForecast(reason="disabled")
    elif isinstance(kma, KmaHub):
        result = kma.forecast_current(region)
    else:
        result = kma.forecast_current()  # 단일 격자 KmaService(허브 연결 전)
    # 데이터가 없는 응답(pending·disabled 등)은 브라우저가 붙들지 않게 한다(ADR-104)
    response.headers["Cache-Control"] = "public, max-age=60" if result.available else "no-store"
    return result

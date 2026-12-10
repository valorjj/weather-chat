"""오늘의 체감 기록 API (ADR-131). BoardSnapshot(WS 방송·서명)을 건드리지 않는 별도 경로."""

from fastapi import APIRouter, HTTPException, Request

from app.aggregator import _iso
from app.diary import DiaryResponse, build_flow, kst_day_start, slot_of
from app.regions import DEFAULT_REGION_CODE, get_region

router = APIRouter()


@router.get("/api/diary")
async def get_diary(request: Request, region: str = DEFAULT_REGION_CODE) -> DiaryResponse:
    s = request.app.state
    if get_region(region) is None:
        raise HTTPException(status_code=422, detail="invalid_region")
    now = s.clock()
    cache = getattr(s, "diary_cache", None)
    if cache is None:
        cache = s.diary_cache = {}
    hit = cache.get(region)
    if hit is not None and 0 <= now - hit[0] < s.settings.DIARY_CACHE_SECONDS:
        return hit[1]
    start = kst_day_start(now)
    rows = await s.repo.day_reports(region, start, now)
    resp = DiaryResponse(
        region_code=region,
        date=_iso(start + 9 * 3600)[:10],
        current_slot=slot_of(now),
        flow=build_flow(rows),
        generated_at=_iso(now),
    )
    cache[region] = (now, resp)
    return resp

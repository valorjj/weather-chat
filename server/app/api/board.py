from fastapi import APIRouter, HTTPException, Request

from app.aggregator import BoardSnapshot, build_board_snapshot
from app.regions import DEFAULT_REGION_CODE, get_region

router = APIRouter()


class BoardResponse(BoardSnapshot):
    """`GET /api/board` 응답: BoardSnapshot + 입장 전 '현관' 표시용 읽기 전용 필드(ADR-070).
    WS 로 나가는 BoardSnapshot 은 그대로이고 이 필드는 REST 에만 있다."""

    player_count: int = 0  # 그 지역 모든 방의 플레이어 수 합계(관람자 제외)
    capacity: int = 0  # 방 하나의 정원(0이면 알 수 없음)


@router.get("/api/board")
async def get_board(request: Request, region: str = DEFAULT_REGION_CODE) -> BoardResponse:
    s = request.app.state
    if get_region(region) is None:
        raise HTTPException(status_code=422, detail="invalid_region")
    snap = await build_board_snapshot(
        s.store, s.repo, s.settings, s.clock(), s.kma_for(region), region
    )
    hub = getattr(s, "hub", None)
    return BoardResponse(
        **snap.model_dump(),
        player_count=hub.region_player_count(region) if hub else 0,
        capacity=s.settings.ROOM_CAPACITY,
    )

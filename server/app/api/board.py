from fastapi import APIRouter, Request

from app.aggregator import BoardSnapshot, build_board_snapshot

router = APIRouter()


class BoardResponse(BoardSnapshot):
    """`GET /api/board` 응답: BoardSnapshot + 입장 전 '현관' 표시용 읽기 전용 필드(ADR-070).
    WS 로 나가는 BoardSnapshot 은 그대로이고 이 필드는 REST 에만 있다."""

    player_count: int = 0  # 지금 입장해 있는 플레이어 수(관람자 제외)
    capacity: int = 0  # 방 정원(0이면 알 수 없음)


@router.get("/api/board")
async def get_board(request: Request) -> BoardResponse:
    s = request.app.state
    kma = s.kma.current() if s.kma else None
    snap = await build_board_snapshot(s.store, s.repo, s.settings, s.clock(), kma)
    room = getattr(s, "room", None)
    return BoardResponse(
        **snap.model_dump(),
        player_count=room.player_count if room else 0,
        capacity=room.capacity if room else 0,
    )

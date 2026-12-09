from fastapi import APIRouter, Request

from app.aggregator import BoardSnapshot, build_board_snapshot

router = APIRouter()


@router.get("/api/board")
async def get_board(request: Request) -> BoardSnapshot:
    s = request.app.state
    kma = s.kma.current() if s.kma else None
    return await build_board_snapshot(s.store, s.repo, s.settings, s.clock(), kma)

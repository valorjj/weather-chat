"""초대 방 생성 API (docs/13-invite-office.md, ADR-151·152)."""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api.reports import _session_id
from app.invite import InviteError
from app.regions import get_place
from app.room.manager import _iso_utc

logger = logging.getLogger(__name__)
router = APIRouter()


class InviteRequest(BaseModel):
    place_id: str
    hours: int


@router.post("/api/invite", status_code=201)
async def create_invite(body: InviteRequest, request: Request):
    """초대 방 만들기. host_key 는 방장 증명(WS join 의 host_key)이며 여기서만 나온다."""
    s = request.app.state
    session_id = _session_id(request)
    origin = get_place(body.place_id)
    ip = request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "")
    try:
        if origin is None:
            raise InviteError(422, "invalid_place")
        rec = s.invites.create(origin, body.hours, session_id, ip.strip())
    except InviteError as e:
        headers = {"Retry-After": str(e.retry_after)} if e.retry_after else None
        content: dict = {"detail": e.detail}
        if e.retry_after:
            content["retry_after_seconds"] = e.retry_after
        return JSONResponse(status_code=e.status, content=content, headers=headers)
    return {
        "token": rec.token,
        "host_key": rec.host_key,
        "expires_at": _iso_utc(rec.expires_at),
        "expires_in_seconds": rec.expires_at - s.clock(),
        "place": {"id": origin.id, "label": origin.label, "region": origin.region},
        "capacity": s.settings.INVITE_CAPACITY,
    }

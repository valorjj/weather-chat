"""`/ws/room` 엔드포인트 (docs/02-architecture.md §5.3)."""

import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.moderation.filter import is_allowed
from app.nickname import valid_input_nickname
from app.room.manager import Member, RoomManager, _error, normalize_character, normalize_color

logger = logging.getLogger(__name__)
router = APIRouter()


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


@router.websocket("/ws/room")
async def room_ws(ws: WebSocket) -> None:
    room: RoomManager = ws.app.state.room
    await ws.accept()
    member: Member | None = None
    try:
        while True:
            event = await ws.receive()
            if event["type"] == "websocket.disconnect":
                break
            text = event.get("text")
            try:
                msg = json.loads(text) if text is not None else None
            except json.JSONDecodeError:
                msg = None
            if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
                await _reply(ws, room, member, _error("invalid_message", "잘못된 메시지입니다"))
                continue
            kind = msg["type"]

            if member is None:
                if kind != "join":
                    await ws.send_json(_error("join_required", "먼저 join 해야 합니다"))
                    continue
                member = await _handle_join(ws, room, msg)
                if member is _REJECTED:
                    break
                continue

            if kind == "move" and _is_int(msg.get("x")) and _is_int(msg.get("y")):
                await room.move(member, msg["x"], msg["y"])
            elif kind == "chat" and isinstance(msg.get("text"), str):
                await room.chat(member, msg["text"])
            elif kind == "appearance":
                await room.appearance(member, msg.get("kind"), msg.get("color"))
            elif kind == "sit":
                await room.sit(member, msg.get("sitting", True) is True)
            elif kind == "promote":
                await room.promote(member)
            else:
                await room.send_error(member, "invalid_message", "잘못된 메시지입니다")
    except WebSocketDisconnect:
        pass
    except RuntimeError:  # 이미 닫힌 소켓
        pass
    finally:
        if isinstance(member, Member):
            # 연결 취소(서버 종료 등) 중에도 정리·퇴장 알림이 끝까지 실행되도록 보호
            await asyncio.shield(room.disconnect(member))


_REJECTED = object()  # room_full 로 종료해야 할 때의 표식


async def _reply(ws: WebSocket, room: RoomManager, member: Member | None, message: dict) -> None:
    if member is None:
        await ws.send_json(message)
    else:
        await room.send_error(member, message["code"], message["message"])


async def _handle_join(ws: WebSocket, room: RoomManager, msg: dict):
    """join 처리. 성공하면 Member, 재시도 가능한 오류면 None, 종료해야 하면 _REJECTED."""
    session_id, nickname = msg.get("session_id"), msg.get("nickname")
    try:
        sid = str(uuid.UUID(session_id)) if isinstance(session_id, str) else None
    except ValueError:
        sid = None
    if sid is None:
        await ws.send_json(_error("invalid_session", "session_id 가 UUID 형식이 아닙니다"))
        return None
    nick = nickname.strip() if isinstance(nickname, str) else ""
    if not valid_input_nickname(nick) or not is_allowed(nick):
        await ws.send_json(_error("invalid_nickname", "닉네임이 올바르지 않습니다"))
        return None
    member = await room.join(
        ws,
        sid,
        ws.app.state.tagger.display_name(nick, sid),
        normalize_character(msg.get("character")),
        normalize_color(msg.get("color")),
    )
    if member is None:
        await ws.close()
        return _REJECTED
    return member

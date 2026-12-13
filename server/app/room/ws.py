"""`/ws/room` 엔드포인트 (docs/02-architecture.md §5.3)."""

import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.invite import InviteReject, InviteRoom
from app.moderation.filter import is_allowed
from app.nickname import valid_input_nickname
from app.regions import DEFAULT_PLACE_ID, get_place
from app.room.hub import RoomHub
from app.room.manager import _UNSET, Member, _error, normalize_character, normalize_color

logger = logging.getLogger(__name__)
router = APIRouter()


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


@router.websocket("/ws/room")
async def room_ws(ws: WebSocket) -> None:
    hub: RoomHub = ws.app.state.hub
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
                await _reply(ws, hub, member, _error("invalid_message", "잘못된 메시지입니다"))
                continue
            kind = msg["type"]

            if member is None:
                if kind != "join":
                    await ws.send_json(_error("join_required", "먼저 join 해야 합니다"))
                    continue
                member = await _handle_join(ws, hub, msg)
                if member is _REJECTED:
                    break
                continue

            room = hub.rooms.get(member.place_id)
            if room is None:  # 방이 정리된 뒤 도착한 메시지
                continue
            if kind == "move" and _is_int(msg.get("x")) and _is_int(msg.get("y")):
                ep = msg.get("epoch")
                await room.move(member, msg["x"], msg["y"], ep if _is_int(ep) else None)
            elif kind == "chat" and isinstance(msg.get("text"), str):
                await room.chat(member, msg["text"])
            elif kind == "appearance":
                await room.appearance(
                    member, msg.get("kind"), msg.get("color"), msg.get("outfit", _UNSET)
                )
            elif kind == "trinket":
                await _handle_trinket(ws, room, member, msg)
            elif kind in _NOTE_KINDS:
                await _handle_note(ws, room, member, kind, msg)
            elif kind == "sit":
                await room.sit(member, msg.get("sitting", True) is True)
            elif kind == "promote":
                await room.promote(member)
            elif kind in ("kick", "close_room"):  # 초대 방 방장 전용(ADR-151)
                invites = ws.app.state.invites
                err = (
                    await invites.host_kick(member, msg.get("session_id"))
                    if kind == "kick"
                    else await invites.host_close(member)
                )
                if err is not None:
                    await room.send_error(member, *err)
            else:
                await room.send_error(member, "invalid_message", "잘못된 메시지입니다")
    except WebSocketDisconnect:
        pass
    except RuntimeError:  # 이미 닫힌 소켓
        pass
    finally:
        if isinstance(member, Member):
            # 연결 취소(서버 종료 등) 중에도 정리·퇴장 알림이 끝까지 실행되도록 보호
            await asyncio.shield(hub.disconnect(member))


async def _verified_trinket(ws: WebSocket, msg: dict) -> tuple[bool, str | None]:
    """(통과 여부, 소품 key). 비우기(None)는 열쇠 없이 통과, 고르기는 서버가 소유를 확인한다."""
    trinket = msg.get("trinket")
    if trinket is None:
        return True, None
    ok = await ws.app.state.collection.owns(msg.get("collection_key"), trinket)
    return ok, trinket if ok else None


async def _handle_trinket(ws: WebSocket, room, member: Member, msg: dict) -> None:
    ok, trinket = await _verified_trinket(ws, msg)
    if not ok:  # 안 가진 소품·모르는 소품·열쇠 오류: 상태를 바꾸지 않는다
        await room.send_error(member, "trinket_not_owned", "가지고 있지 않은 소품이에요")
        return
    await room.set_trinket(member, trinket)


_NOTE_KINDS = frozenset({"note_add", "note_like", "note_report"})


def _client_ip(ws: WebSocket) -> str:
    return ws.headers.get("cf-connecting-ip") or (ws.client.host if ws.client else "")


async def _handle_note(ws: WebSocket, room, member: Member, kind: str, msg: dict) -> None:
    """쪽지 메시지(ADR-168). 사람 식별은 메시지의 collection_key, 칸은 서버가 아는 위치를 쓴다."""
    key, ip = msg.get("collection_key"), _client_ip(ws)
    if kind == "note_add":
        await room.note_add(member, msg.get("text"), key, ip)
    elif kind == "note_like":
        await room.note_like(member, msg.get("id"), key, ip)
    else:
        await room.note_report(member, msg.get("id"), key, ip)


_REJECTED = object()  # room_full 로 종료해야 할 때의 표식


async def _reply(ws: WebSocket, hub: RoomHub, member: Member | None, message: dict) -> None:
    room = hub.rooms.get(member.place_id) if member is not None else None
    if room is None:
        await ws.send_json(message)
    else:
        await room.send_error(member, message["code"], message["message"])


async def _handle_join(ws: WebSocket, hub: RoomHub, msg: dict):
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
    invite: InviteRoom | None = None
    is_host = False
    if msg.get("invite") is not None:  # 초대 링크 입장: place_id 는 무시한다
        try:
            invite, is_host = ws.app.state.invites.admit(msg["invite"], sid, msg.get("host_key"))
        except InviteReject as e:
            await ws.send_json(_error(e.code, e.message))
            await ws.close()
            return _REJECTED
    raw = msg.get("place_id")
    place = (
        invite.place
        if invite is not None
        else (
            get_place(DEFAULT_PLACE_ID if raw in (None, "") else raw)
            if (raw in (None, "") or isinstance(raw, str))
            else None
        )
    )
    if place is None:  # 장소 없음은 강남(구버전 호환). 모르는 값은 재시도 가능한 오류
        await ws.send_json(_error("invalid_place", "알 수 없는 장소입니다"))
        return None
    _, trinket = await _verified_trinket(ws, msg)  # 입장 때 틀린 소품은 그냥 빈손
    note_who = ws.app.state.notes.who(msg.get("collection_key"))  # 내 쪽지 표시·공감 소식용
    member = await hub.join(
        ws,
        place,
        sid,
        ws.app.state.tagger.display_name(nick, sid),
        normalize_character(msg.get("character")),
        normalize_color(msg.get("color")),
        msg.get("outfit"),
        invite=invite,
        is_host=is_host,
        trinket=trinket,
        note_who=note_who,
    )
    if member is None:
        await ws.close()
        return _REJECTED
    return member

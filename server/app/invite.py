"""초대 전용 사내 익명방 수명주기 (docs/13-invite-office.md, ADR-151·152).

모든 상태는 프로세스 메모리에만 둔다(DB·파일 없음). 서버가 재시작되면 모든 초대 방이 사라진다.
토큰·방장 키·대화 원문은 로그에 남기지 않는다(로그에는 방 id 만).
"""

import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from app.api.feedback import _Windows
from app.config import Settings
from app.regions import Place
from app.room.hub import INVITE_TEMPLATE
from app.room.manager import Member, _iso_utc

if TYPE_CHECKING:
    from app.room.hub import RoomHub

logger = logging.getLogger(__name__)

INVITE_PREFIX = "invite:"
INVITE_KINDS = frozenset({"office", "gu", "city"})  # 오피스 지구 16 + 구·시 37 (역은 제외)
ALLOWED_HOURS = (1, 3, 12)
TOMBSTONE_SECONDS = 86400  # 만료·종료된 토큰의 거절 사유를 기억하는 시간(토큰 문자열만)
TOMBSTONE_MAX = 10000

CLOSE_EXPIRED = "expired"
CLOSE_BY_HOST = "closed_by_host"


class InviteError(Exception):
    """생성 API 오류: (HTTP 상태, detail, 재시도 대기 초)."""

    def __init__(self, status: int, detail: str, retry_after: int = 0) -> None:
        super().__init__(detail)
        self.status, self.detail, self.retry_after = status, detail, retry_after


class InviteReject(Exception):
    """WS 입장 거절: 클라이언트에 error code 로 간다."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(code)
        self.code, self.message = code, message


@dataclass(eq=False)
class InviteRoom:
    token: str
    place: Place  # 임시 장소(id = invite:<방 id>)
    origin: Place  # 방장이 고른 실제 장소(지역·제보 집계용)
    expires_at: int  # epoch 초
    host_key: str
    banned: set[str] = field(default_factory=set)  # 내보내진 session_id
    warned: bool = False
    closed: bool = False
    close_reason: str = ""

    @property
    def reject_code(self) -> str:
        return "invite_expired" if self.close_reason == CLOSE_EXPIRED else "invite_closed"

    def meta(self) -> dict:
        """welcome 의 invite 항목(방장 여부는 방이 멤버별로 덧붙인다)."""
        return {"expires_at": _iso_utc(self.expires_at)}


_REJECT = {
    "invite_not_found": "초대 링크가 올바르지 않아요",
    "invite_expired": "초대 링크가 만료됐어요",
    "invite_closed": "방이 닫혔어요",
    "invite_kicked": "이 방에는 들어갈 수 없어요",
}


def _reject(code: str) -> InviteReject:
    return InviteReject(code, _REJECT[code])


class InviteRegistry:
    def __init__(self, settings: Settings, hub: "RoomHub", clock) -> None:
        self._s = settings
        self._hub = hub
        self._clock = clock  # epoch 초(int)
        self._by_token: dict[str, InviteRoom] = {}
        self._by_place: dict[str, InviteRoom] = {}
        self._tombstones: dict[str, tuple[str, int]] = {}  # token → (close_reason, 닫힌 시각)
        self._creates = _Windows()
        self._salt = secrets.token_bytes(16)  # IP 해시용(프로세스 수명)

    # ---- 생성 ----
    def who(self, ip: str) -> str:
        return hmac.new(self._salt, ip.encode(), hashlib.sha256).hexdigest()[:16]

    def create(self, origin: Place, hours: int, session_id: str, ip: str) -> InviteRoom:
        s, now = self._s, self._clock()
        if origin.kind not in INVITE_KINDS:
            raise InviteError(422, "invalid_place")
        if hours not in ALLOWED_HOURS:
            raise InviteError(422, "invalid_hours")
        keys = (
            (f"s:{session_id}", s.INVITE_CREATES_PER_SESSION_HOUR),
            (f"ip:{self.who(ip)}", s.INVITE_CREATES_PER_IP_HOUR),
        )
        for key, limit in keys:
            wait = self._creates.retry_after(key, now, ((3600, limit),))
            if wait:
                raise InviteError(429, "rate_limited", wait)
        if len(self._by_token) >= s.INVITE_MAX_OPEN:
            raise InviteError(503, "too_many_rooms")
        token = secrets.token_urlsafe(16)
        room_id = secrets.token_hex(6)
        place = Place(
            id=INVITE_PREFIX + room_id,
            kind="invite",
            region=origin.region,
            label=f"{origin.label} 사무실",
            template=INVITE_TEMPLATE,
            variant=0,
            sign={"origin": origin.id},
        )
        rec = InviteRoom(
            token=token,
            place=place,
            origin=origin,
            expires_at=now + hours * 3600,
            host_key=secrets.token_urlsafe(16),
        )
        self._by_token[token] = rec
        self._by_place[place.id] = rec
        for key, _ in keys:
            self._creates.record(key, now)
        logger.info("초대 방 열림: %s (%d시간)", room_id, hours)
        return rec

    # ---- 입장 ----
    def admit(self, token: object, session_id: str, host_key: object) -> tuple[InviteRoom, bool]:
        """입장 검사. 거절하면 InviteReject. 돌려주는 bool 은 방장 증명 여부."""
        rec = self._by_token.get(token) if isinstance(token, str) else None
        if rec is None:
            dead = self._tombstones.get(token) if isinstance(token, str) else None
            if dead is None:
                raise _reject("invite_not_found")
            raise _reject("invite_expired" if dead[0] == CLOSE_EXPIRED else "invite_closed")
        if rec.closed:
            raise _reject(rec.reject_code)
        if self._clock() >= rec.expires_at:  # 정리 주기를 기다리지 않고 거절
            raise _reject("invite_expired")
        if session_id in rec.banned:
            raise _reject("invite_kicked")
        is_host = isinstance(host_key, str) and hmac.compare_digest(
            host_key.encode(), rec.host_key.encode()
        )
        return rec, is_host

    def of_member(self, member: Member) -> InviteRoom | None:
        return self._by_place.get(member.place_id)

    # ---- 방장 ----
    async def host_kick(self, member: Member, target: object) -> tuple[str, str] | None:
        """내보내기. 실패하면 (code, message), 성공하면 None."""
        rec = self.of_member(member)
        if rec is None or not member.is_host:
            return ("not_host", "방장만 할 수 있어요")
        if not isinstance(target, str) or target == member.session_id:
            return ("invalid_target", "내보낼 수 없는 대상이에요")
        if target not in rec.banned and len(rec.banned) >= self._s.INVITE_MAX_BANNED:
            return ("too_many_kicked", "더 이상 내보낼 수 없어요")
        if not await self._hub.evict_from(
            rec.place.id, target, "invite_kicked", _REJECT["invite_kicked"]
        ):
            return ("invalid_target", "내보낼 수 없는 대상이에요")
        rec.banned.add(target)  # 세션 기준 재입장 차단
        return None

    async def host_close(self, member: Member) -> tuple[str, str] | None:
        rec = self.of_member(member)
        if rec is None or not member.is_host:
            return ("not_host", "방장만 할 수 있어요")
        await self.close(rec, CLOSE_BY_HOST)
        return None

    # ---- 종료·주기 작업 ----
    async def close(self, rec: InviteRoom, reason: str) -> None:
        if rec.closed:
            return
        rec.closed = True  # 먼저 표시해 새 입장을 막는다
        rec.close_reason = reason
        self._by_token.pop(rec.token, None)
        self._by_place.pop(rec.place.id, None)
        self._tombstones[rec.token] = (reason, self._clock())
        while len(self._tombstones) > TOMBSTONE_MAX:
            del self._tombstones[next(iter(self._tombstones))]
        await self._hub.close_room(rec.place.id, {"type": "invite_closed", "reason": reason})
        logger.info("초대 방 닫힘: %s (%s)", rec.place.id[len(INVITE_PREFIX) :], reason)

    async def sweep(self) -> None:
        """만료 알림·종료·오래된 거절 기록 정리. 한 방의 실패가 다른 방을 막지 않는다."""
        now = self._clock()
        for rec in list(self._by_token.values()):
            try:
                if now >= rec.expires_at:
                    await self.close(rec, CLOSE_EXPIRED)
                elif not rec.warned and rec.expires_at - now <= self._s.INVITE_WARN_SECONDS:
                    rec.warned = True
                    room = self._hub.rooms.get(rec.place.id)
                    if room is not None:
                        await room.broadcast(
                            {
                                "type": "invite_expiring",
                                "expires_at": _iso_utc(rec.expires_at),
                                "seconds_left": rec.expires_at - now,
                            }
                        )
            except Exception:
                logger.exception("초대 방 정리 실패")
        cutoff = now - TOMBSTONE_SECONDS
        for tok in [t for t, (_, at) in self._tombstones.items() if at < cutoff]:
            del self._tombstones[tok]

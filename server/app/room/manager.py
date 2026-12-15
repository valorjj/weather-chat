"""인메모리 방 상태와 브로드캐스트 (단일 프로세스 MVP, docs/02-architecture.md §5.3).

모든 전송은 `_deliver` 한 곳을 지난다. 다중 워커로 확장하면 이 메서드(와 broadcast)를
Redis Pub/Sub 기반으로 교체한다. 상태 변경과 전송은 `asyncio.Lock` 으로 직렬화한다.
"""

import asyncio
import logging
import random
import time
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, Protocol

from app.notes import clean_text
from app.room.tilemap import Tilemap
from app.room.wardrobe import Outfit, empty_outfit, normalize_outfit

if TYPE_CHECKING:
    from app.notes import NoteService

logger = logging.getLogger(__name__)

# 캐릭터 종류: 남 m · 여 f (ADR-041). 입장 메시지의 허용값이며 누락·잘못된 값은 기본값 m.
CHARACTER_KINDS = frozenset({"m", "f"})
DEFAULT_CHARACTER = "m"


def normalize_character(value: object) -> str:
    return value if isinstance(value, str) and value in CHARACTER_KINDS else DEFAULT_CHARACTER


# 옷 색 변형 수(시트 {m,f}_0..7, ADR-035·041). None 이면 클라이언트가 닉네임 태그로 자동 정한다.
COLOR_COUNT = 8
APPEARANCE_MIN_INTERVAL_MS = 1000


def normalize_color(value: object) -> int | None:
    """0..COLOR_COUNT-1 정수만 허용(bool 제외). 그 밖은 None(자동)."""
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < COLOR_COUNT:
        return value
    return None


# 채팅 기록(ADR-051): 통과한 채팅 최근 100개를 30분 동안만 메모리에 보관한다(재시작 시 사라짐).
CHAT_LOG_MAX = 100
CHAT_LOG_TTL_S = 30 * 60
MOVE_BURST_MS = 500  # 이동 속도 제한이 허용하는 몰림 폭(ADR-135). 100ms 간격 기준 약 5칸


def _iso_utc(epoch_s: float) -> str:
    return datetime.fromtimestamp(epoch_s, UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


_DIRS = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}


class Connection(Protocol):
    async def send_json(self, data: Any) -> None: ...
    async def close(self, code: int = 1000) -> None: ...


@dataclass(eq=False)
class Member:
    session_id: str
    nickname: str
    role: str  # "player" | "spectator"
    ws: Connection
    x: int = 0
    y: int = 0
    dir: str = "down"
    character: str = DEFAULT_CHARACTER
    color: int | None = None
    sitting: bool = False  # 벤치에 앉은 상태 (ADR-048). 이동하면 자동으로 일어난다.
    outfit: Outfit = field(default_factory=empty_outfit)  # 꾸미기 옷차림(ADR-073)
    last_move_ms: float | None = None  # 이동 속도 제한의 "다음 허용 시각"(GCRA). 이름은 옛 값 호환
    move_epoch: int = 0  # 이동 거부가 일어날 때마다 +1. 이전 epoch 로 온 이동은 버린다(ADR-135)
    last_chat_ms: float | None = None
    last_appearance_ms: float | None = None
    place_id: str = ""  # RoomHub 가 채운다(퇴장 때 어느 방인지 찾는 용도)
    is_host: bool = False  # 초대 방 방장(host_key 로 증명한 연결만, ADR-151)
    trinket: str | None = None  # 들고 다니는 소품 key(서버가 소유를 확인한 값만, ADR-167)
    last_trinket_ms: float | None = None
    note_who: str | None = None  # 쪽지용 익명 식별자(열쇠 파생 해시, ADR-168). 방 안에서만 쓴다
    last_note_ms: float | None = None

    def player_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "nickname": self.nickname,
            "x": self.x,
            "y": self.y,
            "dir": self.dir,
            "character": self.character,
            "color": self.color,
            "sitting": self.sitting,
            "outfit": dict(self.outfit),
            "trinket": self.trinket,
        }

    def you(self) -> dict:
        return {
            "session_id": self.session_id,
            "nickname": self.nickname,
            "role": self.role,
            "character": self.character,
        }


_UNSET: Any = object()  # appearance 메시지에 outfit 필드가 없음을 나타내는 표식
BoardProvider = Callable[[], Awaitable[dict]]
ChatFilter = Callable[[str], bool]


def _kma_sig(kma: dict | None) -> tuple | None:
    """기상청 실황이 눈에 띄게 바뀌면(기온·하늘·강수·지연 여부·관측 시각) 보드를 다시 보낸다."""
    if not kma:
        return None
    return (kma["observed_at"], kma["temp_c"], kma["sky"], kma["precip"], kma["stale"])


class RoomManager:
    def __init__(
        self,
        tilemap: Tilemap,
        *,
        capacity: int,
        spectator_capacity: int,
        move_min_interval_ms: int,
        chat_min_interval_ms: int,
        move_burst_ms: int = MOVE_BURST_MS,
        appearance_min_interval_ms: int = APPEARANCE_MIN_INTERVAL_MS,
        board_provider: BoardProvider,
        chat_filter: ChatFilter,
        clock_ms: Callable[[], float] | None = None,
        wall_clock_s: Callable[[], float] | None = None,
        seed: int | None = None,
        place: dict | None = None,
        outfit_override: Callable[[str], Outfit] | None = None,
        full_code: str = "room_full",
        invite_meta: dict | None = None,
        notes: "NoteService | None" = None,
    ) -> None:
        self._notes = notes  # 쪽지(ADR-168). 초대 방에서는 쓰지 않는다
        # 초대 방(ADR-151): 옷 강제·정원 초과 코드·welcome 에 실을 만료 정보. 일반 방은 모두 기본값
        self._outfit_override = outfit_override
        self._full_code = full_code
        self.invite_meta = invite_meta
        self.closed = False  # shutdown 뒤에는 입장을 받지 않는다
        self.place = place  # {id, label, kind, region}. welcome 에 실린다(ADR-080). None 이면 생략
        self.region: str = place["region"] if place else "SEOUL_GANGNAM"
        self.tilemap = tilemap
        self.capacity = capacity
        self.spectator_capacity = spectator_capacity
        self.move_min_interval_ms = move_min_interval_ms
        self.move_burst_ms = move_burst_ms
        self.chat_min_interval_ms = chat_min_interval_ms
        self.appearance_min_interval_ms = appearance_min_interval_ms
        self._board_provider = board_provider
        self._chat_filter = chat_filter
        self._clock_ms = clock_ms or (lambda: time.monotonic() * 1000)
        self._wall_clock_s = wall_clock_s or time.time
        self._chat_log: deque[tuple[float, str, str, str]] = deque(maxlen=CHAT_LOG_MAX)
        self._rng = random.Random(seed)
        self._lock = asyncio.Lock()
        self._members: dict[str, Member] = {}
        self._board_sig: tuple | None = None

    # ---- 조회 ----
    @property
    def is_invite(self) -> bool:
        return bool(self.place and self.place.get("kind") == "invite")

    @property
    def player_count(self) -> int:
        return sum(1 for m in self._members.values() if m.role == "player")

    @property
    def spectator_count(self) -> int:
        return len(self._members) - self.player_count

    @property
    def member_count(self) -> int:
        return len(self._members)

    def reset_board_sig(self) -> None:
        """방이 비면 기준값을 버린다(다시 열릴 때 입장 시점 현황판이 새 기준값이 된다)."""
        self._board_sig = None

    def has_member(self, session_id: str) -> bool:
        return session_id in self._members

    def _players(self) -> list[Member]:
        return [m for m in self._members.values() if m.role == "player"]

    def _capacity_msg(self) -> dict:
        n = self.player_count
        return {
            "type": "capacity",
            "player_count": n,
            "capacity": self.capacity,
            "seat_available": n < self.capacity,
        }

    # ---- 전송 (유일한 전송 경로) ----
    async def _deliver(self, member: Member, message: dict) -> bool:
        try:
            await member.ws.send_json(message)
            return True
        except Exception:
            return False

    async def _send_all_locked(
        self, message: "dict | Callable[[Member], dict]", *, exclude: Member | None = None
    ) -> None:
        """모든 연결에 전송(메시지가 함수면 연결마다 만든다). 실패한 연결은 정리하고
        그 영향(player_left 등)을 이어서 알린다."""
        queue: deque = deque([message])
        excludes = {id(exclude)} if exclude else set()
        while queue:
            msg = queue.popleft()
            dead = [
                m
                for m in list(self._members.values())
                if id(m) not in excludes
                and not await self._deliver(m, msg(m) if callable(msg) else msg)
            ]
            excludes = set()
            for m in dead:
                queue.extend(self._remove_locked(m))

    def _remove_locked(self, member: Member) -> list[dict]:
        """상태에서 제거하고 알려야 할 메시지 목록을 돌려준다."""
        if self._members.get(member.session_id) is not member:
            return []
        del self._members[member.session_id]
        if member.role != "player":
            return []
        return [{"type": "player_left", "session_id": member.session_id}, self._capacity_msg()]

    async def broadcast(self, message: dict) -> None:
        async with self._lock:
            if message.get("type") in ("report_added", "board_updated") and "board" in message:
                self._board_sig = self._signature(message["board"])
            await self._send_all_locked(message)

    # ---- 스폰 ----
    def _spawn_tile(self) -> tuple[int, int]:
        occupied = {(m.x, m.y) for m in self._players()}
        free = [s for s in self.tilemap.spawn_points() if s not in occupied]
        if free:
            return self._rng.choice(free)
        start = self._rng.choice(self.tilemap.spawn_points())
        seen, q = {start}, deque([start])
        while q:
            x, y = q.popleft()
            if (x, y) not in occupied:
                return (x, y)
            for dx, dy in _DIRS:
                n = (x + dx, y + dy)
                if n not in seen and self.tilemap.is_walkable(*n):
                    seen.add(n)
                    q.append(n)
        return start

    # ---- 입장 / 퇴장 ----
    async def join(
        self,
        ws: Connection,
        session_id: str,
        nickname: str,
        character: str = DEFAULT_CHARACTER,
        color: int | None = None,
        outfit: object = None,
        is_host: bool = False,
        trinket: str | None = None,
        note_who: str | None = None,
    ) -> Member | None:
        """입장 처리. 정원이 모두 찼으면 room_full 을 보내고 None 을 돌려준다(호출자가 종료)."""
        board = await self._board_provider()
        async with self._lock:
            if self.closed:  # 입장 도중 방이 닫힌 경우
                await self._deliver(
                    Member(session_id, nickname, "spectator", ws),
                    _error("invite_closed", "방이 닫혔어요"),
                )
                return None
            if self._board_sig is None:  # 새 방: 입장 때 본 현황판이 기준값
                self._board_sig = self._signature(board)
            old = self._members.get(session_id)
            if old is not None:
                member = Member(
                    session_id,
                    old.nickname,
                    old.role,
                    ws,
                    old.x,
                    old.y,
                    old.dir,
                    old.character,
                    old.color,
                    old.sitting,
                )
                member.is_host = is_host
                member.outfit = dict(old.outfit)  # 재접속: 서버가 가진 현재 옷차림 유지
                member.trinket = None if self.is_invite else (trinket or old.trinket)
                member.last_trinket_ms = old.last_trinket_ms
                member.last_move_ms, member.last_chat_ms = old.last_move_ms, old.last_chat_ms
                # move_epoch 는 새 연결이라 0 (welcome 에서 클라이언트도 0 으로 맞춘다)
                member.last_appearance_ms = old.last_appearance_ms
                member.note_who = None if self.is_invite else note_who or old.note_who
                member.last_note_ms = old.last_note_ms
                await self._deliver(old, _error("replaced", "다른 연결로 대체되었습니다"))
                try:
                    await old.ws.close()
                except Exception:
                    pass
                self._members[session_id] = member
                await self._send_welcome_locked(member, board)
                return member

            if self.player_count < self.capacity:
                role = "player"
            elif self.spectator_count < self.spectator_capacity:
                role = "spectator"
            else:
                await self._deliver(
                    Member(session_id, nickname, "spectator", ws),
                    _error(self._full_code, "방이 가득 찼습니다"),
                )
                return None

            member = Member(
                session_id,
                nickname,
                role,
                ws,
                character=normalize_character(character),
                color=normalize_color(color),
            )
            member.is_host = is_host
            member.outfit = self._outfit_for(outfit, member.character)
            member.trinket = None if self.is_invite else trinket  # 초대 방은 익명: 소품도 비움
            if role == "player":
                member.x, member.y = self._spawn_tile()
            member.note_who = None if self.is_invite else note_who
            self._members[session_id] = member
            await self._send_welcome_locked(member, board)
            if role == "player":
                await self._send_all_locked(
                    {"type": "player_joined", "player": member.player_dict()}, exclude=member
                )
                await self._send_all_locked(self._capacity_msg(), exclude=member)
            return member

    def _outfit_for(self, outfit: object, character: str) -> Outfit:
        """초대 방은 클라이언트가 보낸 옷을 무시하고 정장으로 덮어쓴다(ADR-151)."""
        if self._outfit_override is not None:
            return self._outfit_override(character)
        return normalize_outfit(outfit, character)

    async def _send_welcome_locked(self, member: Member, board: dict) -> None:
        """welcome(+이 장소의 쪽지). 쪽지 조회가 실패해도 입장은 된다. 공감 소식은 따로 보낸다."""
        notes: list[dict] = []
        news = 0
        svc = self._notes
        if svc is not None and not self.is_invite and self.place:
            try:
                notes = await svc.list_for(self.place["id"], member.note_who)
                if member.note_who:
                    news = await svc.news(member.note_who)
            except Exception:
                logger.exception("쪽지 불러오기 실패")
        await self._deliver(member, self._welcome(member, board, notes))
        if news > 0:
            await self._deliver(member, {"type": "note_news", "count": news})

    def _welcome(self, member: Member, board: dict, notes: list[dict] | None = None) -> dict:
        extra = {"place": self.place} if self.place else {}
        if notes:  # 비어 있으면 키를 싣지 않는다(클라이언트는 없음 = 빈 목록)
            extra["notes"] = notes
        if self.invite_meta is not None:
            extra["invite"] = {**self.invite_meta, "is_host": member.is_host}
        return {
            **extra,
            "type": "welcome",
            "you": member.you(),
            "players": [m.player_dict() for m in self._players()],
            "board": board,
            "capacity": self.capacity,
            "player_count": self.player_count,
            "recent_chat": self._recent_chat(),
        }

    def _recent_chat(self) -> list[dict]:
        """30분 안의 최근 채팅(오래된 것부터). 퇴장한 사람의 글도 닉네임으로 남는다."""
        cutoff = self._wall_clock_s() - CHAT_LOG_TTL_S
        return [
            {"ts": _iso_utc(ts), "session_id": sid, "nickname": nick, "text": text}
            for ts, sid, nick, text in self._chat_log
            if ts >= cutoff
        ]

    async def send_to_session(self, session_id: str, message: dict) -> bool:
        """그 세션 한 명에게만 보낸다(제보 결과 report_result 등). 방에 없으면 False."""
        async with self._lock:
            member = self._members.get(session_id)
            return member is not None and await self._deliver(member, message)

    async def send_error(self, member: Member, code: str, message: str) -> None:
        async with self._lock:
            await self._deliver(member, _error(code, message))

    async def evict(
        self,
        session_id: str,
        code: str = "replaced",
        message: str = "다른 방으로 이동했습니다",
    ) -> bool:
        """같은 session_id 가 다른 방에 입장했을 때(ADR-080)·방장이 내보낼 때(ADR-151) 내보낸다."""
        async with self._lock:
            old = self._members.get(session_id)
            if old is None:
                return False
            await self._deliver(old, _error(code, message))
            try:
                await old.ws.close()
            except Exception:
                pass
            for msg in self._remove_locked(old):
                await self._send_all_locked(msg)
            return True

    async def shutdown(self, message: dict) -> None:
        """방을 닫는다(초대 방 만료·일찍 닫기). 모두에게 알리고 연결을 끊고 대화 기록을 버린다."""
        async with self._lock:
            self.closed = True
            members = list(self._members.values())
            self._members.clear()
            self._chat_log.clear()
            for m in members:
                await self._deliver(m, message)
                try:
                    await m.ws.close()
                except Exception:
                    pass

    async def disconnect(self, member: Member) -> None:
        async with self._lock:
            for msg in self._remove_locked(member):
                await self._send_all_locked(msg)

    # ---- 클라이언트 메시지 ----
    async def move(self, member: Member, x: int, y: int, epoch: int | None = None) -> None:
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            if member.role != "player":
                await self._deliver(
                    member, _error("invalid_message", "관람자는 이동할 수 없습니다")
                )
                return
            if epoch is not None and epoch != member.move_epoch:
                # 거부 전에 보낸 이동이 뒤늦게 도착: 거부 응답이 이미 가는 중이라 무시
                return
            now = self._clock_ms()
            step = _DIRS.get((x - member.x, y - member.y))
            # 속도 제한은 평균 속도만 본다: 지연으로 이동이 뭉쳐 도착해도 burst 안이면 통과
            tat = member.last_move_ms if member.last_move_ms is not None else now
            too_fast = tat - now > self.move_burst_ms
            if step is None or too_fast or not self.tilemap.is_walkable(x, y):
                member.move_epoch += 1
                await self._deliver(
                    member,
                    {
                        "type": "move_rejected",
                        "x": member.x,
                        "y": member.y,
                        "dir": member.dir,
                        "epoch": member.move_epoch,
                    },
                )
                return
            member.x, member.y, member.dir = x, y, step
            member.last_move_ms = max(tat, now) + self.move_min_interval_ms
            member.sitting = False  # 이동하면 자동으로 일어남(클라이언트는 player_moved 로 처리)
            await self._send_all_locked(
                {
                    "type": "player_moved",
                    "session_id": member.session_id,
                    "x": x,
                    "y": y,
                    "dir": step,
                }
            )

    async def sit(self, member: Member, sitting: bool) -> None:
        """벤치에 앉기/일어나기 (ADR-048). 앉기는 벤치 바로 아래 칸에서만, 한 칸에 1명."""
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            if member.role != "player":
                await self._deliver(member, _error("invalid_message", "관람자는 앉을 수 없습니다"))
                return
            if member.sitting == sitting:
                return
            if sitting:
                taken = any(
                    m is not member and m.sitting and (m.x, m.y) == (member.x, member.y)
                    for m in self._players()
                )
                if not self.tilemap.can_sit_at(member.x, member.y) or taken:
                    await self._deliver(
                        member,
                        {"type": "sit_rejected", "reason": "taken" if taken else "no_bench"},
                    )
                    return
                member.dir = "down"
            member.sitting = sitting
            await self._send_all_locked(
                {
                    "type": "player_sat",
                    "session_id": member.session_id,
                    "sitting": sitting,
                    "x": member.x,
                    "y": member.y,
                    "dir": member.dir,
                }
            )

    async def chat(self, member: Member, text: str) -> None:
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            reason = None
            text = text.strip()
            now = self._clock_ms()
            if member.role != "player":
                reason = "spectator"
            elif not 1 <= len(text) <= 40:
                reason = "invalid"
            elif (
                member.last_chat_ms is not None
                and now - member.last_chat_ms < self.chat_min_interval_ms
            ):
                reason = "rate_limited"
            elif not self._chat_filter(text):
                reason = "banned"
            if reason:
                await self._deliver(member, {"type": "chat_rejected", "reason": reason})
                return
            member.last_chat_ms = now
            wall = self._wall_clock_s()
            self._chat_log.append((wall, member.session_id, member.nickname, text))
            await self._send_all_locked(
                {
                    "type": "chat",
                    "session_id": member.session_id,
                    "nickname": member.nickname,
                    "text": text,
                    "ts": _iso_utc(wall),
                }
            )

    async def appearance(
        self, member: Member, character: object, color: object, outfit: object = _UNSET
    ) -> None:
        """외형(성별·옷 색) 변경 (ADR-047). 값이 잘못되면 무시, 너무 잦으면 거절."""
        if character not in CHARACTER_KINDS or normalize_color(color) is None:
            return
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            now = self._clock_ms()
            last = member.last_appearance_ms
            if last is not None and now - last < self.appearance_min_interval_ms:
                await self._deliver(
                    member, {"type": "appearance_rejected", "reason": "rate_limited"}
                )
                return
            member.last_appearance_ms = now
            member.character, member.color = character, normalize_color(color)
            if outfit is _UNSET:  # 구버전(outfit 없음): 값 유지, 성별 바뀌면 맞는 옷만
                outfit = member.outfit
            member.outfit = self._outfit_for(outfit, character)
            msg = {"type": "player_updated", "player": member.player_dict()}
            if member.role == "player":
                await self._send_all_locked(msg)  # 관람자는 화면에 그려지지 않으므로 본인에게만
            else:
                await self._deliver(member, msg)

    async def set_trinket(self, member: Member, trinket: str | None) -> None:
        """들고 다니는 소품 변경(ADR-167). 소유 확인은 호출자(ws)가 끝낸 값만 온다.
        초대 방(익명)은 항상 비운다. 너무 잦으면 거절."""
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            now = self._clock_ms()
            last = member.last_trinket_ms
            if last is not None and now - last < self.appearance_min_interval_ms:
                await self._deliver(member, {"type": "trinket_rejected", "reason": "rate_limited"})
                return
            member.last_trinket_ms = now
            member.trinket = None if self.is_invite else trinket
            msg = {"type": "player_updated", "player": member.player_dict()}
            if member.role == "player":
                await self._send_all_locked(msg)
            else:
                await self._deliver(member, msg)

    # ---- 쪽지 (ADR-168) ----
    def _note_gate(self, member: Member, raw_key: object) -> tuple[str | None, str | None]:
        """쪽지 요청 공통 검사(락 안). (사람 식별자, 거절 사유). 간격 제한도 여기서 센다."""
        svc = self._notes
        if svc is None or self.is_invite or not self.place:
            return None, "unavailable"  # 초대 방은 쓰지도 보이지도 않는다
        if member.role != "player":
            return None, "spectator"
        who = svc.who(raw_key)
        if who is None:
            return None, "key_required"
        now = self._clock_ms()
        last = member.last_note_ms
        if last is not None and now - last < svc.settings.NOTE_ACTION_MIN_INTERVAL_MS:
            return None, "rate_limited"
        member.last_note_ms = now
        member.note_who = who
        return who, None

    async def _note_reject(self, member: Member, reason: str, note_id: int | None = None) -> None:
        msg: dict = {"type": "note_rejected", "reason": reason}
        if note_id is not None:
            msg["id"] = note_id
        await self._deliver(member, msg)

    async def note_add(self, member: Member, text: object, raw_key: object, raw_ip: str) -> None:
        """지금 선 칸에 쪽지를 놓는다. 칸·시각은 서버가 가진 값만 쓴다(클라이언트 좌표 불신)."""
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            who, reason = self._note_gate(member, raw_key)
            if reason is None:
                cleaned, reason = clean_text(text)
            if reason is None:
                x, y = member.x, member.y
                tm = self.tilemap
                if member.sitting or not tm.is_walkable(x, y) or tm.can_sit_at(x, y):
                    reason = "bad_tile"
            if reason is not None:
                await self._note_reject(member, reason)
                return
            svc = self._notes
            assert svc is not None and who is not None and cleaned is not None
            try:
                res = await svc.add(self.place["id"], x, y, cleaned, who, svc.ip(raw_ip))
            except Exception:
                logger.exception("쪽지 저장 실패")
                await self._note_reject(member, "error")
                return
            if res["status"] != "ok":
                await self._note_reject(member, res["status"])
                return
            note = res["note"]
            await self._send_all_locked(
                lambda m: {
                    "type": "note_added",
                    "note": {**note, "mine": m.note_who == who, "liked": False},
                }
            )
            for nid in res["evicted"]:
                await self._send_all_locked({"type": "note_removed", "id": nid, "reason": "pushed"})

    async def note_like(
        self, member: Member, note_id: object, raw_key: object, raw_ip: str
    ) -> None:
        """공감 켜기/끄기(사람당 1회). 요청자에게는 내 공감 상태(liked)를 같이 보낸다."""
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            who, reason = self._note_gate(member, raw_key)
            if reason is None and not _is_id(note_id):
                reason = "not_found"
            if reason is not None:
                await self._note_reject(member, reason, note_id if _is_id(note_id) else None)
                return
            svc = self._notes
            assert svc is not None and who is not None
            try:
                res = await svc.like(self.place["id"], note_id, who, svc.ip(raw_ip))
            except Exception:
                logger.exception("쪽지 공감 실패")
                await self._note_reject(member, "error", note_id)
                return
            if res["status"] not in ("liked", "unliked"):
                await self._note_reject(member, res["status"], note_id)
                return
            liked = res["status"] == "liked"
            if any(m.note_who == res["author"] for m in self._members.values()):
                await svc.repo.mark_seen(
                    note_id
                )  # 쓴 사람이 지금 보고 있으면 '다음에 오면' 알림에서 뺀다
            await self._send_all_locked(
                lambda m: {
                    "type": "note_updated",
                    "id": note_id,
                    "likes": res["likes"],
                    **({"liked": liked} if m is member else {}),
                }
            )

    async def note_report(
        self, member: Member, note_id: object, raw_key: object, raw_ip: str
    ) -> None:
        """신고. 서로 다른 사람 3명이면 숨김(모두에게 note_removed). 중복 신고는 세지 않는다."""
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            who, reason = self._note_gate(member, raw_key)
            if reason is None and not _is_id(note_id):
                reason = "not_found"
            if reason is not None:
                await self._note_reject(member, reason, note_id if _is_id(note_id) else None)
                return
            svc = self._notes
            assert svc is not None and who is not None
            try:
                res = await svc.report(self.place["id"], note_id, who, svc.ip(raw_ip))
            except Exception:
                logger.exception("쪽지 신고 실패")
                await self._note_reject(member, "error", note_id)
                return
            if res["status"] not in ("reported", "duplicate"):
                await self._note_reject(member, res["status"], note_id)
                return
            await self._deliver(member, {"type": "note_reported", "id": note_id})
            if res.get("hidden"):
                await self._send_all_locked(
                    {"type": "note_removed", "id": note_id, "reason": "hidden"}
                )

    async def notes_removed(self, ids: list[int], reason: str) -> None:
        """주기 정리가 만료시킨 쪽지를 방 사람들에게 알린다."""
        async with self._lock:
            for nid in ids:
                await self._send_all_locked({"type": "note_removed", "id": nid, "reason": reason})

    async def promote(self, member: Member) -> None:
        async with self._lock:
            if self._members.get(member.session_id) is not member:
                return
            if member.role != "spectator":
                reason = "not_spectator"
            elif self.player_count >= self.capacity:
                reason = "full"
            else:
                member.role = "player"
                member.x, member.y = self._spawn_tile()
                member.dir = "down"
                await self._deliver(
                    member,
                    {"type": "promoted", "you": member.you(), "player": member.player_dict()},
                )
                await self._send_all_locked(
                    {"type": "player_joined", "player": member.player_dict()}, exclude=member
                )
                await self._send_all_locked(self._capacity_msg())
                return
            await self._deliver(member, {"type": "promote_rejected", "reason": reason})

    # ---- 현황판 주기 갱신 ----
    @staticmethod
    def _signature(board: dict) -> tuple:
        return (
            tuple(board["active_props"]),
            tuple((k["keyword"], k["count"]) for k in board["top_keywords"]),
            board["dominant_mood"],
            tuple(sorted((board.get("mood_counts") or {}).items())),
            board.get("dominant_gap"),
            tuple(sorted((board.get("gap_counts") or {}).items())),
            _kma_sig(board.get("kma")),
        )

    async def refresh_board(self) -> bool:
        """보드를 다시 계산해 active_props·top_keywords·dominant_mood 가 바뀌었으면 전송.

        첫 호출은 기준값만 저장한다(전송 없음). 전송했으면 True.
        """
        return await self.apply_board(await self._board_provider())

    async def apply_board(self, board: dict) -> bool:
        """이미 계산된 보드를 반영한다(지역당 1회 계산 → 그 지역 방들에 적용, docs/10 §1.3)."""
        sig = self._signature(board)
        async with self._lock:
            prev, self._board_sig = self._board_sig, sig
            if prev is None or prev == sig:
                return False
            await self._send_all_locked({"type": "board_updated", "board": board})
            return True


def _is_id(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and 0 < v < 2**53


def _error(code: str, message: str) -> dict:
    return {"type": "error", "code": code, "message": message}

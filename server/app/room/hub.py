"""장소(place) → RoomManager 허브 (docs/10-regions.md §1.3·§2.4, ADR-080~088).

방은 처음 입장할 때 만들고, 빈 뒤 `idle_reap_seconds` 가 지나면 지운다(기본 강남 광장은 유지).
같은 session_id 가 다른 방에 들어오면 이전 방에서 내보낸다. 전체 접속 수 상한을 둔다.
"""

import logging
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TYPE_CHECKING

from app.config import Settings
from app.regions import DEFAULT_PLACE_ID, Place
from app.room.manager import ChatFilter, Connection, Member, RoomManager, _error
from app.room.tilemap import Tilemap, TilemapError, check_common_rules, load_tilemap
from app.room.wardrobe import office_suit_outfit

if TYPE_CHECKING:
    from app.invite import InviteRoom
    from app.notes import NoteService

logger = logging.getLogger(__name__)

# 맵 템플릿·변형 → 맵 파일 (docs/10-regions.md §4.1, ADR-100). 경로를 정하는 곳은 여기 한 곳뿐이다.
# station_cross 의 변형 0 은 강남 맵(MAP_PATH), 변형 n>=1 은 같은 폴더의 station_cross_v{n}.json,
# alley_market(R12)·riverside_park(R14)·hanok_old_town(T68)·modern_cbd(T69)는 {template}_v{n}.json.
# MAP_PATH 를 다른 이름의 파일로 바꾸면(테스트·임시 맵) 모든 장소가 그 맵 하나를 쓴다.
DEFAULT_TEMPLATE = "station_cross"
DEFAULT_MAP_NAME = "gangnam_plaza.json"
# 초대 방(ADR-151) 임시 장소의 템플릿. 맵 파일(office_floor_v0.json)은 T74가 만든다.
# 파일이 없으면 template_map_path 가 기존 맵(강남)으로 대신한다(폴백).
INVITE_TEMPLATE = "office_floor"
MapKey = tuple[str, int]  # (template, variant)


def template_map_path(template: str, variant: int, settings: Settings) -> Path:
    """station_cross 변형 0 = MAP_PATH(강남), 그 밖은 `{template}_v{variant}.json`.

    alley_market·riverside_park·hanok_old_town 은 변형 0도 `_v0`.
    맵 파일이 없는 템플릿은 강남 맵으로 대신한다."""
    base = settings.MAP_PATH
    if base.name != DEFAULT_MAP_NAME:
        return base
    if template == DEFAULT_TEMPLATE and variant == 0:
        return base
    path = base.parent / f"{template}_v{variant}.json"
    if template == DEFAULT_TEMPLATE or path.exists():
        return path
    return base


def load_template_maps(keys: set[MapKey], settings: Settings) -> dict[MapKey, Tilemap]:
    """(템플릿, 변형)별 맵을 한 번씩 읽는다(같은 파일은 공유). 규칙 위반 맵은 시작 실패."""
    by_path: dict[Path, Tilemap] = {}
    out: dict[MapKey, Tilemap] = {}
    for key in sorted(keys | {(DEFAULT_TEMPLATE, 0)}):
        path = template_map_path(*key, settings)
        if path not in by_path:
            tm = load_tilemap(path)
            try:
                check_common_rules(tm)
            except TilemapError as e:
                raise TilemapError(f"{path}: {e}") from None
            by_path[path] = tm
        out[key] = by_path[path]
    return out


def place_info(place: Place) -> dict:
    info = {
        "id": place.id,
        "label": place.label,
        "kind": place.kind,
        "region": place.region,
        "template": place.template,
        "variant": place.variant,
    }
    if place.kind == "invite":  # 제보는 방 id 가 아닌 고른 실제 장소로 보낸다(방 id 를 남기지 않음)
        info["report_place_id"] = place.sign.get("origin")
    return info


BoardFor = Callable[[str], Awaitable[dict]]


class RoomHub:
    def __init__(
        self,
        *,
        tilemaps: dict[MapKey, Tilemap],
        settings: Settings,
        board_for: BoardFor,
        chat_filter: ChatFilter,
        clock_ms: Callable[[], float] | None = None,
        wall_clock_s: Callable[[], float] | None = None,
        seed: int | None = None,
        now_s: Callable[[], float] = time.monotonic,
        pinned: frozenset[str] = frozenset({DEFAULT_PLACE_ID}),
        on_activity: Callable[[str], object] | None = None,
        notes: "NoteService | None" = None,
    ) -> None:
        self._notes = notes
        self._on_activity = on_activity  # 사람이 있는 지역 알림(기상청 touch)
        self._tilemaps = tilemaps
        self._settings = settings
        self._board_for = board_for
        self._chat_filter = chat_filter
        self._clock_ms = clock_ms
        self._wall_clock_s = wall_clock_s
        self._seed = seed
        self._now = now_s
        self._pinned = pinned
        self.idle_reap_seconds = settings.ROOM_IDLE_REAP_SECONDS
        self.total_cap = settings.TOTAL_CONNECTION_CAP
        self.rooms: dict[str, RoomManager] = {}
        self._empty_since: dict[str, float] = {}
        self._session_place: dict[str, str] = {}
        self._region_gen: dict[str, int] = {}  # 지역 보드 갱신 요청 횟수(입장 중 놓친 갱신 확인용)

    # ---- 방 ----
    def room_for(self, place: Place, invite_meta: dict | None = None) -> RoomManager:
        room = self.rooms.get(place.id)
        if room is None:
            tilemap = (
                self._tilemaps.get((place.template, place.variant))
                or self._tilemaps.get((place.template, 0))
                or self._tilemaps[(DEFAULT_TEMPLATE, 0)]
            )
            region = place.region

            async def provider(region: str = region) -> dict:
                return await self._board_for(region)

            s = self._settings
            invite = place.kind == "invite"
            room = RoomManager(
                tilemap,
                capacity=s.INVITE_CAPACITY if invite else s.ROOM_CAPACITY,
                spectator_capacity=0 if invite else s.SPECTATOR_CAPACITY,
                move_min_interval_ms=s.MOVE_MIN_INTERVAL_MS,
                move_burst_ms=s.MOVE_BURST_MS,
                chat_min_interval_ms=s.CHAT_MIN_INTERVAL_MS,
                board_provider=provider,
                chat_filter=self._chat_filter,
                clock_ms=self._clock_ms,
                wall_clock_s=self._wall_clock_s,
                seed=self._seed,
                place=place_info(place),
                outfit_override=office_suit_outfit if invite else None,
                full_code="invite_full" if invite else "room_full",
                invite_meta=invite_meta if invite else None,
                notes=self._notes,
            )
            self.rooms[place.id] = room
        self._empty_since.pop(place.id, None)
        return room

    def total_members(self) -> int:
        return sum(r.member_count for r in self.rooms.values())

    def region_player_count(self, region: str) -> int:
        return sum(
            r.player_count for r in self.rooms.values() if r.region == region and not r.is_invite
        )

    def place_player_counts(self) -> dict[str, int]:
        """공개 장소별 인원. 초대 방은 나오지 않는다(ADR-151)."""
        return {
            pid: r.player_count
            for pid, r in self.rooms.items()
            if r.player_count > 0 and not r.is_invite
        }

    def _active_regions(self) -> set[str]:
        return {r.region for r in self.rooms.values() if r.member_count > 0}

    # ---- 입장/퇴장 ----
    async def join(
        self,
        ws: Connection,
        place: Place,
        session_id: str,
        nickname: str,
        character: str,
        color: int | None,
        outfit: object = None,
        *,
        invite: "InviteRoom | None" = None,
        is_host: bool = False,
        trinket: str | None = None,
        note_who: str | None = None,
    ) -> Member | None:
        """입장. 정원·접속 상한 초과면 오류를 보내고 None(호출자가 연결 종료)."""
        if session_id not in self._session_place and self.total_members() >= self.total_cap:
            try:
                await ws.send_json(_error("server_busy", "지금 붐벼요. 잠시 뒤 다시 와 주세요"))
            except Exception:
                pass
            return None
        prev_id = self._session_place.get(session_id)
        if prev_id is not None and prev_id != place.id:
            prev = self.rooms.get(prev_id)
            if prev is not None:
                await prev.evict(session_id)
                self._mark_if_empty(prev_id)
        if invite is not None and invite.closed:  # 위의 await 사이에 닫힌 방을 되살리지 않는다
            try:
                await ws.send_json(_error(invite.reject_code, "방이 닫혔어요"))
            except Exception:
                pass
            return None
        room = self.room_for(place, invite.meta() if invite is not None else None)
        self._touch(place.region)
        gen = self._region_gen.get(place.region, 0)
        member = await room.join(
            ws, session_id, nickname, character, color, outfit, is_host, trinket, note_who
        )
        if member is None:
            self._mark_if_empty(place.id)
            return None
        member.place_id = place.id
        self._session_place[session_id] = place.id
        if self._region_gen.get(place.region, 0) != gen:  # 입장 중 수집이 끝났다면 한 번 더 맞춘다
            await self.refresh_region(place.region)
        return member

    async def disconnect(self, member: Member) -> None:
        room = self.rooms.get(member.place_id)
        if room is None:
            return
        await room.disconnect(member)
        if not room.has_member(member.session_id) and (
            self._session_place.get(member.session_id) == member.place_id
        ):
            del self._session_place[member.session_id]
        self._mark_if_empty(member.place_id)

    def _touch(self, region: str) -> None:
        if self._on_activity is not None:
            try:
                self._on_activity(region)
            except Exception:
                logger.exception("지역 활동 알림 실패")

    def _mark_if_empty(self, place_id: str) -> None:
        room = self.rooms.get(place_id)
        if room is not None and room.member_count == 0:
            room.reset_board_sig()
            self._empty_since.setdefault(place_id, self._now())

    # ---- 정리 ----
    def reap(self) -> list[str]:
        """빈 지 `idle_reap_seconds` 넘은 방을 지운다(고정 방 제외). 지운 장소 id 목록."""
        now = self._now()
        reaped = []
        for pid, room in list(self.rooms.items()):
            if room.member_count > 0:
                self._empty_since.pop(pid, None)
                continue
            if pid in self._pinned or room.is_invite:  # 초대 방은 만료 때 InviteRegistry 가 닫는다
                continue
            since = self._empty_since.setdefault(pid, now)
            if now - since >= self.idle_reap_seconds:
                del self.rooms[pid]
                del self._empty_since[pid]
                reaped.append(pid)
        if reaped:
            logger.info("빈 방 %d곳 정리", len(reaped))
        return reaped

    # ---- 초대 방 (ADR-151) ----
    async def close_room(self, place_id: str, message: dict) -> None:
        """방을 목록에서 빼고 모두에게 message 를 보낸 뒤 연결을 끊는다. 대화 상태도 버린다."""
        room = self.rooms.pop(place_id, None)
        self._empty_since.pop(place_id, None)
        for sid in [k for k, v in self._session_place.items() if v == place_id]:
            del self._session_place[sid]
        if room is not None:
            await room.shutdown(message)

    async def evict_from(self, place_id: str, session_id: str, code: str, message: str) -> bool:
        room = self.rooms.get(place_id)
        if room is None or not await room.evict(session_id, code, message):
            return False
        if self._session_place.get(session_id) == place_id:
            del self._session_place[session_id]
        return True

    # ---- 쪽지 정리 (ADR-168) ----
    async def sweep_notes(self) -> int:
        """만료된 쪽지를 지우고 그 장소 방에 알린다. 지운(화면에 있던) 쪽지 수."""
        if self._notes is None:
            return 0
        gone = await self._notes.purge()
        by_place: dict[str, list[int]] = {}
        for pid, nid in gone:
            by_place.setdefault(pid, []).append(nid)
        for pid, ids in by_place.items():
            room = self.rooms.get(pid)
            if room is not None:
                await room.notes_removed(ids, "expired")
        return len(gone)

    # ---- 방송 ----
    async def send_to_session(self, session_id: str, message: dict) -> bool:
        """어느 방에 있든 그 세션 한 명에게만 보낸다. 접속 중이 아니면 False."""
        room = self.rooms.get(self._session_place.get(session_id, ""))
        return room is not None and await room.send_to_session(session_id, message)

    async def broadcast_region(self, region: str, message: dict) -> None:
        """그 지역의 살아 있는 모든 방에 보낸다(report_added)."""
        for room in list(self.rooms.values()):
            if room.region == region:
                await room.broadcast(message)

    async def broadcast(self, message: dict) -> None:
        for room in list(self.rooms.values()):
            await room.broadcast(message)

    async def refresh_boards(self) -> int:
        """사람이 있는 방의 지역만, 지역당 1회 계산해 그 지역 방들에 반영한다. 계산한 지역 수."""
        regions = self._active_regions()
        for region in regions:
            self._touch(region)  # 오래 머무는 사람이 있어도 수집이 끊기지 않게
            board = await self._board_for(region)
            for room in list(self.rooms.values()):
                if room.region == region and room.member_count > 0:
                    await room.apply_board(board)
        return len(regions)

    async def refresh_region(self, region: str) -> bool:
        """한 지역의 보드를 한 번 계산해 사람이 있는 그 지역 방들에 반영한다(기상청 수집 직후).

        사람이 없으면 계산하지 않는다. 계산했으면 True.
        """
        self._region_gen[region] = self._region_gen.get(region, 0) + 1
        if region not in self._active_regions():
            return False
        board = await self._board_for(region)
        for room in list(self.rooms.values()):
            if room.region == region and room.member_count > 0:
                await room.apply_board(board)
        return True

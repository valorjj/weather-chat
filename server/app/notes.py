"""쪽지 규칙·서비스 (ADR-165 A, ADR-168).

장소(place)의 바닥 칸에 놓는 40자 쪽지. 쓴 사람·공감하는 사람은 수집첩 열쇠에서 파생한 해시로만
식별한다(새 개인정보 없음). 본문은 채팅·제보와 같은 필터(`is_allowed`)·마스킹(`mask_pii`)을 지난다.
열쇠·IP·본문은 로그에 남기지 않는다.
"""

import logging
import re
from collections.abc import Callable

from app.config import Settings
from app.harness.preprocess import mask_pii
from app.moderation.filter import is_allowed
from app.store.notes_repo import NotesRepo
from app.trinkets import Hasher, kst_day, valid_key

logger = logging.getLogger(__name__)

NOTE_MAX_LEN = 40


def clean_text(raw: object) -> tuple[str | None, str | None]:
    """(정리된 본문, 거절 사유). 사유: invalid(비었거나 40자 초과·문자열 아님) | banned.
    길이는 정리(앞뒤·연속 공백) 뒤 원문으로 재고, 금칙어는 마스킹 전 원문으로 검사한다."""
    if not isinstance(raw, str) or len(raw) > NOTE_MAX_LEN * 4:  # 터무니없이 긴 입력은 바로 거절
        return None, "invalid"
    text = re.sub(r"\s+", " ", raw).strip()
    if not 1 <= len(text) <= NOTE_MAX_LEN:
        return None, "invalid"
    if not is_allowed(text):
        return None, "banned"
    return mask_pii(text), None


class NoteService:
    def __init__(
        self,
        settings: Settings,
        repo: NotesRepo,
        secret: bytes,
        clock: Callable[[], int],
    ) -> None:
        self.settings = settings
        self.repo = repo
        self.hasher = Hasher(secret)
        self.clock = clock

    def who(self, raw_key: object) -> str | None:
        """열쇠 → 쪽지용 식별자. 형식이 틀리거나 없으면 None."""
        return self.hasher.note(raw_key) if valid_key(raw_key) else None

    def ip(self, raw_ip: str) -> str:
        return self.hasher.ip(raw_ip)

    async def list_for(self, place_id: str, who: str | None) -> list[dict]:
        return await self.repo.list_for(place_id, who, self.clock())

    async def news(self, who: str) -> int:
        return await self.repo.news(who, self.clock())

    async def add(self, place_id: str, x: int, y: int, text: str, who: str, ip: str) -> dict:
        s, now = self.settings, self.clock()
        return await self.repo.add(
            place_id,
            x,
            y,
            text,
            who,
            ip,
            kst_day(now),
            now,
            ttl=s.NOTE_TTL_SECONDS,
            place_max=s.NOTE_PLACE_MAX,
            limit_who=s.NOTE_DAILY_LIMIT,
            limit_ip=s.NOTE_DAILY_LIMIT_PER_IP,
        )

    async def like(self, place_id: str, note_id: int, who: str, ip: str) -> dict:
        s, now = self.settings, self.clock()
        res = await self.repo.like(
            place_id,
            note_id,
            who,
            ip,
            kst_day(now),
            now,
            limit_who=s.NOTE_LIKES_PER_DAY,
            limit_ip=s.NOTE_LIKES_PER_DAY_IP,
        )
        return res

    async def report(self, place_id: str, note_id: int, who: str, ip: str) -> dict:
        s, now = self.settings, self.clock()
        return await self.repo.report(
            place_id,
            note_id,
            who,
            ip,
            kst_day(now),
            now,
            hide_count=s.NOTE_REPORT_HIDE_COUNT,
            limit_who=s.NOTE_REPORTS_PER_DAY,
            limit_ip=s.NOTE_REPORTS_PER_DAY_IP,
        )

    async def purge(self) -> list[tuple[str, int]]:
        return await self.repo.purge(self.clock())

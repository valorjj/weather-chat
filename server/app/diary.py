"""오늘의 체감 기록: 한국 시각 오늘 제보를 시간대별로 묶어 한 줄 흐름으로 (ADR-131).

규칙만 쓴다(LLM 없음). 입력은 이미 마스킹·금칙어 필터를 지난 저장 제보뿐이다.
"""

from pydantic import BaseModel

from app.moderation.filter import is_allowed

KST_OFFSET = 9 * 3600
# (키, 시작 시각) — 끝은 다음 시작. 새벽 0~6·아침 6~11·낮 11~17·저녁 17~21·밤 21~24
SLOTS = (("DAWN", 0), ("MORNING", 6), ("DAY", 11), ("EVENING", 17), ("NIGHT", 21))
SLOT_KEYS = tuple(k for k, _ in SLOTS)
FAINT_BELOW = 2  # 이 건수 미만(1건)이면 보여 주되 흐리게


class DiaryGroup(BaseModel):
    slots: list[str]  # 합쳐진 시간대 키(시간 순, 이어진 것만)
    mood: str
    keyword: str | None = None
    count: int
    faint: bool  # 표본이 적다(1건)


class DiaryResponse(BaseModel):
    region_code: str
    date: str  # 한국 날짜 YYYY-MM-DD
    current_slot: str
    flow: list[DiaryGroup]
    generated_at: str


def kst_day_start(now: int) -> int:
    """now(epoch초)가 속한 한국 날짜의 0시(epoch초)."""
    return (now + KST_OFFSET) // 86400 * 86400 - KST_OFFSET


def slot_of(epoch: int) -> str:
    hour = (epoch + KST_OFFSET) // 3600 % 24
    key = SLOTS[0][0]
    for k, start in SLOTS:
        if hour >= start:
            key = k
    return key


def _top(freq: dict[str, int], last: dict[str, int]) -> str | None:
    """빈도 최다, 동률은 가장 최근."""
    return max(freq, key=lambda x: (freq[x], last[x])) if freq else None


def build_flow(rows: list[tuple[int, str, list[str]]]) -> list[DiaryGroup]:
    """(created_at, mood, keywords) → 시간대별 대표 무드·단어, 이어진 같은 무드는 합친 흐름."""
    by_slot: dict[str, list[tuple[int, str, list[str]]]] = {}
    for row in rows:
        if row[1] == "UNCLEAR":
            continue
        by_slot.setdefault(slot_of(row[0]), []).append(row)

    per_slot: list[tuple[int, str, str, str | None, int]] = []  # (슬롯 순번, 키, 무드, 단어, 건수)
    for i, key in enumerate(SLOT_KEYS):
        items = by_slot.get(key)
        if not items:
            continue
        mf: dict[str, int] = {}
        ml: dict[str, int] = {}
        for ts, mood, _ in items:
            mf[mood] = mf.get(mood, 0) + 1
            ml[mood] = max(ml.get(mood, 0), ts)
        mood = _top(mf, ml) or items[0][1]
        kf: dict[str, int] = {}
        kl: dict[str, int] = {}
        for ts, m, kws in items:
            if m != mood:  # 대표 무드를 말한 제보의 단어만
                continue
            for kw in dict.fromkeys(kws):
                if kw.strip() and is_allowed(kw):
                    kf[kw] = kf.get(kw, 0) + 1
                    kl[kw] = max(kl.get(kw, 0), ts)
        per_slot.append((i, key, mood, _top(kf, kl), len(items)))

    groups: list[DiaryGroup] = []
    prev_idx = -2
    best = 0  # 합친 그룹 안에서 건수가 가장 많은 시간대(단어 고르기용)
    for idx, key, mood, kw, n in per_slot:
        g = groups[-1] if groups else None
        if g and g.mood == mood and idx == prev_idx + 1:  # 바로 이어진 같은 무드만 합친다
            g.slots.append(key)
            g.count += n
            if n > best and kw:
                g.keyword, best = kw, n
        else:
            groups.append(DiaryGroup(slots=[key], mood=mood, keyword=kw, count=n, faint=False))
            best = n if kw else 0
        prev_idx = idx
    for g in groups:
        g.faint = g.count < FAINT_BELOW
    return groups

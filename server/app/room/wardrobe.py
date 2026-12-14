"""꾸미기 옷차림(outfit) 허용 목록·검증 (ADR-073 서버 단계, docs/02-architecture.md §5.3).

원본은 클라이언트 에셋 폴더 `client/public/assets/wardrobe/{부위}/{키}_{m|f}.png` 이며,
아래 `WARDROBE_ASSETS`는 그 폴더와 같아야 한다(tests/room/test_wardrobe.py 가 어긋나면 실패시킨다).
새 옷 추가: 에셋 파일을 폴더에 넣고 → 여기 한 줄 + 클라이언트 `game/wardrobe.ts` LAYER_ASSETS 한 줄.
"""

from datetime import datetime, timedelta, timezone

PARTS: tuple[str, ...] = ("hair", "top", "bottom", "hat", "face", "bag")

# 옷 키 → (부위, 입을 수 있는 성별). 에셋 파일이 실제로 있는 옷만 둔다.
WARDROBE_ASSETS: dict[str, tuple[str, frozenset[str]]] = {
    # 헤어스타일(T86, ADR-171): 옷 레이어가 아니라 몸 시트 통째 교체.
    # 에셋 폴더는 characters/<키>/ (+ 모자용 변형 <키>_hat/). 남 3·여 4
    "hair_buzz": ("hair", frozenset({"m"})),
    "hair_side": ("hair", frozenset({"m"})),
    "hair_curly": ("hair", frozenset({"m"})),
    "hair_pony": ("hair", frozenset({"f"})),
    "hair_long": ("hair", frozenset({"f"})),
    "hair_bun": ("hair", frozenset({"f"})),
    "hair_hippie": ("hair", frozenset({"f"})),
    # 여자용(top_suit_f)은 T74(ADR-155)가 분홍 블레이저를 남색으로 칠해 만든 정장
    "top_suit": ("top", frozenset({"m", "f"})),
    "top_blazer": ("top", frozenset({"f"})),
    "top_hoodie": ("top", frozenset({"m", "f"})),
    "top_track": ("top", frozenset({"m", "f"})),
    "top_padding": ("top", frozenset({"m", "f"})),
    "top_coat": ("top", frozenset({"m", "f"})),
    "top_tshirt": ("top", frozenset({"m", "f"})),
    "top_knit": ("top", frozenset({"m", "f"})),
    "bottom_slacks": ("bottom", frozenset({"m", "f"})),
    "bottom_jogger": ("bottom", frozenset({"m", "f"})),
    "bottom_skirt": ("bottom", frozenset({"f"})),
    "bottom_shorts": ("bottom", frozenset({"m"})),
    "hat_cap": ("hat", frozenset({"m", "f"})),
    "hat_beanie": ("hat", frozenset({"m", "f"})),
    "hat_bucket": ("hat", frozenset({"m", "f"})),
    "hat_earmuff": ("hat", frozenset({"m", "f"})),
    "hat_fedora": ("hat", frozenset({"m", "f"})),
    "hat_trapper": ("hat", frozenset({"m", "f"})),
    "hat_santa": ("hat", frozenset({"m", "f"})),
    "hat_reindeer": ("hat", frozenset({"m", "f"})),
    # 안경(T84, ADR-170): 에셋 폴더는 wardrobe/face/
    "glasses_round": ("face", frozenset({"m", "f"})),
    "glasses_horn": ("face", frozenset({"m", "f"})),
    "glasses_sun": ("face", frozenset({"m", "f"})),
    "glasses_heart": ("face", frozenset({"m", "f"})),
    "bag_backpack": ("bag", frozenset({"m", "f"})),
    "bag_cross": ("bag", frozenset({"m", "f"})),
    "bag_tote": ("bag", frozenset({"m", "f"})),
    "bag_briefcase": ("bag", frozenset({"m", "f"})),
    "bag_shopping": ("bag", frozenset({"m", "f"})),
}

# 겨울 한정 옷(ADR-131 4단계, T62): 한국 시각 12/1 00:00 ~ 1/15 23:59:59.
# 클라이언트 game/wardrobe.ts isSeasonalAvailable과 같은 판정.
WINTER_ONLY: frozenset[str] = frozenset({"top_knit", "hat_santa", "hat_reindeer"})
KST = timezone(timedelta(hours=9))

Outfit = dict[str, str | None]


def is_seasonal_available(key: str, now: datetime | None = None) -> bool:
    """한정 옷이 아니면 항상 True. 겨울 한정은 KST 12월 전체 + 1월 1~15일(연도를 넘는 기간).
    naive 시각은 KST로 본다."""
    if key not in WINTER_ONLY:
        return True
    if now is None:
        t = datetime.now(KST)
    else:
        t = now.astimezone(KST) if now.tzinfo else now.replace(tzinfo=KST)
    return t.month == 12 or (t.month == 1 and t.day <= 15)


def empty_outfit() -> Outfit:
    return {p: None for p in PARTS}


def normalize_outfit(value: object, character: str, now: datetime | None = None) -> Outfit:
    """모르는 키·부위 불일치·다른 성별 옷·잘못된 형식·기간 밖 한정 옷은 그 칸만 None.
    전체를 거부하지 않는다."""
    out = empty_outfit()
    if not isinstance(value, dict):
        return out
    for part in PARTS:
        key = value.get(part)
        entry = WARDROBE_ASSETS.get(key) if isinstance(key, str) else None
        if entry is None or entry[0] != part or character not in entry[1]:
            continue
        if is_seasonal_available(key, now):
            out[part] = key
    return out


# 초대 방(사내 익명방, ADR-151) 정장. 서버가 입장·옷 변경 때 이 옷으로 덮어쓴다. 정의는 여기 한 곳.
# 남녀 모두 top_suit (여자용은 T74, ADR-155). 성별에 없는 키는 normalize_outfit 이 뺀다.
OFFICE_SUIT: Outfit = {"top": "top_suit", "bottom": "bottom_slacks"}


def office_suit_outfit(character: str) -> Outfit:
    return normalize_outfit(OFFICE_SUIT, character)

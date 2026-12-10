"""꾸미기 옷차림(outfit) 허용 목록·검증 (ADR-073 서버 단계, docs/02-architecture.md §5.3).

원본은 클라이언트 에셋 폴더 `client/public/assets/wardrobe/{부위}/{키}_{m|f}.png` 이며,
아래 `WARDROBE_ASSETS`는 그 폴더와 같아야 한다(tests/room/test_wardrobe.py 가 어긋나면 실패시킨다).
새 옷 추가: 에셋 파일을 폴더에 넣고 → 여기 한 줄 + 클라이언트 `game/wardrobe.ts` LAYER_ASSETS 한 줄.
"""

PARTS: tuple[str, ...] = ("top", "bottom", "hat", "bag")

# 옷 키 → (부위, 입을 수 있는 성별). 에셋 파일이 실제로 있는 옷만 둔다.
WARDROBE_ASSETS: dict[str, tuple[str, frozenset[str]]] = {
    "top_suit": ("top", frozenset({"m"})),
    "top_blazer": ("top", frozenset({"f"})),
    "top_hoodie": ("top", frozenset({"m", "f"})),
    "top_track": ("top", frozenset({"m", "f"})),
    "top_padding": ("top", frozenset({"m", "f"})),
    "top_coat": ("top", frozenset({"m", "f"})),
    "top_tshirt": ("top", frozenset({"m", "f"})),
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
    "bag_backpack": ("bag", frozenset({"m", "f"})),
    "bag_cross": ("bag", frozenset({"m", "f"})),
    "bag_tote": ("bag", frozenset({"m", "f"})),
    "bag_briefcase": ("bag", frozenset({"m", "f"})),
    "bag_shopping": ("bag", frozenset({"m", "f"})),
}

Outfit = dict[str, str | None]


def empty_outfit() -> Outfit:
    return {p: None for p in PARTS}


def normalize_outfit(value: object, character: str) -> Outfit:
    """모르는 키·부위 불일치·다른 성별 옷·잘못된 형식은 그 칸만 None. 전체를 거부하지 않는다."""
    out = empty_outfit()
    if not isinstance(value, dict):
        return out
    for part in PARTS:
        key = value.get(part)
        entry = WARDROBE_ASSETS.get(key) if isinstance(key, str) else None
        if entry is not None and entry[0] == part and character in entry[1]:
            out[part] = key
    return out

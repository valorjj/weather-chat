"""station_cross 템플릿의 변형 표 (docs/10-regions.md §4.1, ADR-100). 표준 라이브러리만.

build_pixellab_tiles.py(거리 그림)와 gen_placeholder_assets.py(맵 JSON)가 함께 읽는다.
변형 0은 지금 강남 맵(maps/gangnam_plaza.json, decor/street_row.png·foot_strip.png)과 바이트가 같다.
변형 n>=1 의 파일 이름: maps/station_cross_v{n}.json, decor/street_row_v{n}.png, decor/foot_strip_v{n}.png.
"""

# (변형 번호, 외벽 후보, 하늘 후보, 발밑 띠 후보, 소품 배치)
#   외벽: street_candidates/facade_{F1_style3|F2_plain3|F3_wide2}.png (480x48)
#   하늘: street_candidates/skyline_{1|2}_480x32.png
#   발밑 띠: street_candidates/footstrip_{A|B}_480x8.png
#   소품 배치: 'base' 지금 배치 / 'grove' base 와 같은 소품(가로수·화분은 ADR-132로 뺌) / 'bench' 벤치·자판기 많은 쪽 (gen_placeholder_assets.LAYOUTS)
STATION_CROSS_VARIANTS = [
    (0, "F3_wide2", 2, "A", "base"),
    (1, "F1_style3", 1, "A", "grove"),
    (2, "F2_plain3", 2, "B", "bench"),
    (3, "F3_wide2", 1, "B", "grove"),
    (4, "F1_style3", 2, "B", "bench"),
    (5, "F2_plain3", 1, "A", "base"),
]
VARIANT_COUNT = len(STATION_CROSS_VARIANTS)


def suffix(variant: int) -> str:
    """변형 0은 옛 이름 그대로(빈 접미사), 나머지는 _v{n}."""
    return "" if variant == 0 else f"_v{variant}"


# ── alley_market (주택가 골목·시장, R12, ADR-109·110) ─────────────────────
# (변형 번호, 외벽 줄 순서(시장 상가·철물/세탁 상가·벽돌 주택; 전광판이 주택 창문 줄만 덮도록 주택은 늘 오른쪽 끝), 시장 좌판 순서(0 과일·1 분식·2 채소), 소품 배치)
# 소품 배치 이름은 tools/build_alley_market.py 의 LAYOUTS. 파일 이름: maps/alley_market_v{n}.json, decor/alley_row_v{n}.png
# (변형 0도 _v0 접미사를 쓴다: station_cross 처럼 '강남 맵' 같은 옛 이름이 없다). 장소별 배정은 tools/build_regions.py
ALLEY_MARKET_VARIANTS = [
    (0, ("market", "hardware", "house"), (0, 1, 2), "base"),
    (1, ("hardware", "market", "house"), (0, 1, 2), "stalls"),
    (2, ("market", "hardware", "house"), (2, 0, 1), "quiet"),
]
# 변형 3 = 을지로 레트로 골목(T70, ADR-147): 외벽·소품·배치가 달라 위 표에 넣지 않고 tools/build_euljiro.py 가 따로 만든다(바닥·담장·슬롯은 변형 0~2 와 같다).
EULJIRO_VARIANT = 3
ALLEY_VARIANT_COUNT = len(ALLEY_MARKET_VARIANTS) + 1


# ── riverside_park (하천·공원 산책로, R14, ADR-112) ─────────────────────
# (변형 번호, 원경 스카이라인 좌·우 순서(a·b = 강 건너 PixelLab 스카이라인 2장), 스카이라인 좌우 뒤집기, 하늘·다리 모양(0~2), 소품 배치)
# 소품 배치 이름은 tools/build_riverside_park.py 의 LAYOUTS. 파일 이름: maps/riverside_park_v{n}.json, decor/park_far_v{n}.png (변형 0도 _v0 접미사)
RIVERSIDE_PARK_VARIANTS = [
    (0, ("b", "a"), False, 0, "base"),
    (1, ("a", "b"), False, 1, "swap"),
    (2, ("a", "b"), True, 2, "garden"),
]
PARK_VARIANT_COUNT = len(RIVERSIDE_PARK_VARIANTS)


# ── hanok_old_town (옛스러운 광화문·종로, T68, ADR-141·142) ─────────────────
# (변형 번호, 외벽 종류 palace 궁궐 돌담+문 / hanok 한옥 지붕선 / mixed 돌담+한옥, 바닥 모양 A·B·C, 이름판 현판 wood 나무 / ink 먹빛·금, 소품 배치 A·B·C)
# 바닥·소품 이름은 tools/build_hanok_old_town.py 의 GRIDS·LAYOUTS. 현판 종류는 클라이언트 placeSign.ts(hanokPlaque)가 변형 번호로 정하며 이 표와 같아야 한다.
# 파일 이름: maps/hanok_old_town_v{n}.json, decor/hanok_{wall,glow,ground}_v{n}.png (변형 0도 _v0 접미사). 장소별 배정은 tools/build_regions.py
HANOK_OLD_TOWN_VARIANTS = [
    (0, "palace", "A", "wood", "A"),
    (1, "hanok", "B", "wood", "B"),
    (2, "mixed", "C", "ink", "C"),
]
HANOK_VARIANT_COUNT = len(HANOK_OLD_TOWN_VARIANTS)


# ── modern_cbd (세련된 도심 오피스 지구, T69, ADR-144) ──────────────────────
# (변형 번호, 안 이름 a 판교형 낮은 유리 사옥+목재 데크 / b 초고층+위쪽 차도+화강석 광장 / c 지식산업센터 박스형+파란 띠+셔틀 정류장)
# 외벽·바닥 그림·소품 배치는 tools/build_modern_cbd.py 의 LAYOUTS. 파일 이름: maps/modern_cbd_v{n}.json, decor/cbd_{wall,ground}_v{n}.png (변형 0도 _v0 접미사).
# 장소별 배정은 tools/build_regions.py (OFFICE_NEW_TEMPLATE)
MODERN_CBD_VARIANTS = [
    (0, "a"),
    (1, "b"),
    (2, "c"),
]
MODERN_CBD_VARIANT_COUNT = len(MODERN_CBD_VARIANTS)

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
ALLEY_VARIANT_COUNT = len(ALLEY_MARKET_VARIANTS)


# ── riverside_park (하천·공원 산책로, R14, ADR-112) ─────────────────────
# (변형 번호, 원경 스카이라인 좌·우 순서(a·b = 강 건너 PixelLab 스카이라인 2장), 스카이라인 좌우 뒤집기, 하늘·다리 모양(0~2), 소품 배치)
# 소품 배치 이름은 tools/build_riverside_park.py 의 LAYOUTS. 파일 이름: maps/riverside_park_v{n}.json, decor/park_far_v{n}.png (변형 0도 _v0 접미사)
RIVERSIDE_PARK_VARIANTS = [
    (0, ("b", "a"), False, 0, "base"),
    (1, ("a", "b"), False, 1, "swap"),
    (2, ("a", "b"), True, 2, "garden"),
]
PARK_VARIANT_COUNT = len(RIVERSIDE_PARK_VARIANTS)

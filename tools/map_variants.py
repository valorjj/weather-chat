"""station_cross 템플릿의 변형 표 (docs/10-regions.md §4.1, ADR-100). 표준 라이브러리만.

build_pixellab_tiles.py(거리 그림)와 gen_placeholder_assets.py(맵 JSON)가 함께 읽는다.
변형 0은 지금 강남 맵(maps/gangnam_plaza.json, decor/street_row.png·foot_strip.png)과 바이트가 같다.
변형 n>=1 의 파일 이름: maps/station_cross_v{n}.json, decor/street_row_v{n}.png, decor/foot_strip_v{n}.png.
"""

# (변형 번호, 외벽 후보, 하늘 후보, 발밑 띠 후보, 소품 배치)
#   외벽: street_candidates/facade_{F1_style3|F2_plain3|F3_wide2}.png (480x48)
#   하늘: street_candidates/skyline_{1|2}_480x32.png
#   발밑 띠: street_candidates/footstrip_{A|B}_480x8.png
#   소품 배치: 'base' 지금 배치 / 'grove' 가로수·화분 많은 쪽 / 'bench' 벤치·자판기 많은 쪽 (gen_placeholder_assets.LAYOUTS)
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

#!/usr/bin/env python3
"""지역 표(regions.json) 생성 도구 (표준 라이브러리만, 결정적 출력).

입력(아래 REGIONS·PLACES 표, 손으로 적음)을 읽어 기상청 격자(nx, ny)를
기상청 공개 DFS 변환식(Lambert Conformal Conic)으로 계산하고
server/app/regions/regions.json 을 쓴다. docs/10-regions.md §1.2, ADR-080~087.

사용: python3 tools/build_regions.py [--check]
  --check: 파일을 쓰지 않고 현재 파일과 같은지만 확인(다르면 종료코드 1).
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from map_variants import ALLEY_VARIANT_COUNT, EULJIRO_VARIANT, HANOK_VARIANT_COUNT, MODERN_CBD_VARIANT_COUNT, PARK_VARIANT_COUNT, VARIANT_COUNT  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "server" / "app" / "regions" / "regions.json"
# 기상청 공식 '동네예보지점좌표' 2단계 행 (tools/extract_kma_grid.py가 만든 CSV, ADR-092)
KMA_CSV = Path(__file__).resolve().parent / "third_party" / "kma_grid" / "grid_seoul_gyeonggi_260930.csv"

# ── 기상청 DFS 격자 변환 (공개 공식) ────────────────────────────────
_RE = 6371.00877  # 지구 반경(km)
_GRID = 5.0  # 격자 간격(km)
_SLAT1, _SLAT2 = 30.0, 60.0  # 표준 위도
_OLON, _OLAT = 126.0, 38.0  # 기준점 경·위도
_XO, _YO = 43, 136  # 기준점 격자 좌표


def latlon_to_grid(lat: float, lon: float) -> tuple[int, int]:
    d2r = math.pi / 180.0
    re = _RE / _GRID
    slat1, slat2 = _SLAT1 * d2r, _SLAT2 * d2r
    olon, olat = _OLON * d2r, _OLAT * d2r
    sn = math.tan(math.pi * 0.25 + slat2 * 0.5) / math.tan(math.pi * 0.25 + slat1 * 0.5)
    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(sn)
    sf = math.tan(math.pi * 0.25 + slat1 * 0.5)
    sf = math.pow(sf, sn) * math.cos(slat1) / sn
    ro = math.tan(math.pi * 0.25 + olat * 0.5)
    ro = re * sf / math.pow(ro, sn)
    ra = math.tan(math.pi * 0.25 + lat * d2r * 0.5)
    ra = re * sf / math.pow(ra, sn)
    theta = lon * d2r - olon
    if theta > math.pi:
        theta -= 2.0 * math.pi
    if theta < -math.pi:
        theta += 2.0 * math.pi
    theta *= sn
    nx = math.floor(ra * math.sin(theta) + _XO + 0.5)
    ny = math.floor(ro - ra * math.cos(theta) + _YO + 0.5)
    return int(nx), int(ny)


# ── 입력 표 ────────────────────────────────────────────────────────
# 격자(nx, ny)는 공식 CSV 값을 쓴다(ADR-092). 위경도는 참고용 대략 좌표(구청·시청)이며,
# 계산 격자가 CSV와 다르면 경고로 알린다.
# (영문 slug, 한글 라벨, 생활권/None, 위도, 경도)
# 생활권은 ADR-087 배정 그대로: downtown 도심 / ne 동북 / nw 서북 / sw 서남 / se 동남.
SEOUL = [
    ("jongno", "종로구", "downtown", 37.5735, 126.9790),
    ("jung", "중구", "downtown", 37.5641, 126.9979),
    ("yongsan", "용산구", "downtown", 37.5324, 126.9906),
    ("seongdong", "성동구", "ne", 37.5634, 127.0369),
    ("gwangjin", "광진구", "ne", 37.5385, 127.0824),
    ("dongdaemun", "동대문구", "ne", 37.5744, 127.0396),
    ("jungnang", "중랑구", "ne", 37.6063, 127.0926),
    ("seongbuk", "성북구", "ne", 37.5894, 127.0167),
    ("gangbuk", "강북구", "ne", 37.6396, 127.0257),
    ("dobong", "도봉구", "ne", 37.6688, 127.0471),
    ("nowon", "노원구", "ne", 37.6542, 127.0568),
    ("eunpyeong", "은평구", "nw", 37.6027, 126.9291),
    ("seodaemun", "서대문구", "nw", 37.5791, 126.9368),
    ("mapo", "마포구", "nw", 37.5663, 126.9019),
    ("yangcheon", "양천구", "sw", 37.5170, 126.8665),
    ("gangseo", "강서구", "sw", 37.5509, 126.8495),
    ("guro", "구로구", "sw", 37.4954, 126.8874),
    ("geumcheon", "금천구", "sw", 37.4569, 126.8955),
    ("yeongdeungpo", "영등포구", "sw", 37.5264, 126.8963),
    ("dongjak", "동작구", "sw", 37.5124, 126.9393),
    ("gwanak", "관악구", "sw", 37.4784, 126.9516),
    ("seocho", "서초구", "se", 37.4837, 127.0324),
    ("gangnam", "강남구", "se", 37.5172, 127.0473),
    ("songpa", "송파구", "se", 37.5145, 127.1059),
    ("gangdong", "강동구", "se", 37.5301, 127.1238),
]
# 경기 시: (slug, 라벨, 위도, 경도, 공식 표의 2단계 행 이름). 구가 여럿인 시는 ADR-092가 정한 구(인구 최다).
GYEONGGI = [
    ("suwon", "수원시", 37.2636, 127.0286, "수원시영통구"),
    ("yongin", "용인시", 37.2411, 127.1775, "용인시기흥구"),
    ("seongnam", "성남시", 37.4200, 127.1267, "성남시분당구"),
    ("ansan", "안산시", 37.3219, 126.8309, "안산시상록구"),
    ("anyang", "안양시", 37.3943, 126.9568, "안양시동안구"),
    ("gwangmyeong", "광명시", 37.4786, 126.8646, "광명시"),
    ("gwacheon", "과천시", 37.4292, 126.9876, "과천시"),
    ("gunpo", "군포시", 37.3617, 126.9352, "군포시"),
    ("uiwang", "의왕시", 37.3449, 126.9683, "의왕시"),
    ("hanam", "하남시", 37.5393, 127.2148, "하남시"),
    ("bucheon", "부천시", 37.5034, 126.7660, "부천시원미구"),
    ("siheung", "시흥시", 37.3800, 126.8029, "시흥시"),
]
LIVING_AREAS = {
    "downtown": "도심권",
    "ne": "동북권",
    "nw": "서북권",
    "sw": "서남권",
    "se": "동남권",
}

# 오피스 지구(T65, ADR-138): 직장인이 많은 동네의 지상 광장. 날씨는 소속 구·시(region)의 것을 쓴다(새 기상청 지역 없음).
# 지명만 쓴다 — 회사·건물·쇼핑몰·전시장 상호는 표시명·별칭·표지판에 쓰지 않는다(tests/regions/test_regions.py가 금지어를 검사).
# 1차는 기존 station_cross 템플릿으로 연다(새 맵 modern_cbd·hanok_old_town은 docs/12 P1·P2). 변형(0~5)은 아래 표로 고정한다(결정적).
# (slug, 표시명, region 코드, 그룹, 표지판 영문, 별칭, 위도, 경도, station_cross 변형)
#   그룹: core 3대 핵심 업무지구 / it IT·테크 밸리 / media 미디어·특화 / gyeonggi 경기
#   표지판 영문은 표지판 폭(116px, 12px 글자 약 15자)에 맞춰 줄였다(Pangyo Techno Valley → Pangyo Techno).
OFFICES = [
    ("teheran", "강남·테헤란로", "SEOUL_GANGNAM", "core", "Teheran-ro", ["강남", "테헤란로", "역삼", "선릉"], 37.504, 127.049, 1),
    ("yeouido", "여의도", "SEOUL_YEONGDEUNGPO", "core", "Yeouido", ["여의도", "증권가"], 37.521, 126.924, 2),
    ("gwanghwamun", "광화문·종로", "SEOUL_JONGNO", "core", "Gwanghwamun", ["광화문", "종로", "시청"], 37.572, 126.977, 3),
    ("euljiro", "을지로", "SEOUL_JUNG", "core", "Euljiro", ["을지로", "힙지로"], 37.566, 126.991, 4),
    ("pangyo", "판교테크노밸리", "GG_SEONGNAM", "it", "Pangyo Techno", ["판교", "테크노밸리", "삼평동", "분당"], 37.402, 127.108, 5),
    ("gasan", "가산디지털단지", "SEOUL_GEUMCHEON", "it", "Gasan Digital", ["가산", "가디", "G밸리"], 37.481, 126.883, 1),
    ("guro", "구로디지털단지", "SEOUL_GURO", "it", "Guro Digital", ["구로", "구디", "G밸리"], 37.485, 126.901, 3),
    ("seongsu", "성수", "SEOUL_SEONGDONG", "it", "Seongsu", ["성수", "뚝섬", "서울숲"], 37.544, 127.056, 2),
    ("magok", "마곡", "SEOUL_GANGSEO", "it", "Magok", ["마곡", "마곡나루", "발산"], 37.560, 126.827, 4),
    ("sangam", "상암DMC", "SEOUL_MAPO", "media", "Sangam DMC", ["상암", "DMC", "디엠씨"], 37.577, 126.890, 5),
    ("yongsan", "용산", "SEOUL_YONGSAN", "media", "Yongsan", ["용산", "삼각지"], 37.529, 126.965, 0),
    ("samseong", "삼성동", "SEOUL_GANGNAM", "media", "Samseong-dong", ["삼성", "삼성동"], 37.514, 127.063, 3),
    ("jamsil", "잠실", "SEOUL_SONGPA", "media", "Jamsil", ["잠실", "석촌호수"], 37.513, 127.100, 1),
    ("seocho", "서초·교대", "SEOUL_SEOCHO", "media", "Seocho", ["서초", "교대", "법조타운"], 37.491, 127.007, 2),
    ("yeongtong", "수원 영통", "GG_SUWON", "gyeonggi", "Yeongtong", ["영통", "망포", "매탄"], 37.251, 127.071, 3),
    ("giheung", "용인 기흥", "GG_YONGIN", "gyeonggi", "Giheung", ["기흥", "죽전", "보정"], 37.275, 127.116, 4),
]
# 새 템플릿으로 바꾼 오피스 지구: slug → (template, variant). 여기 없는 곳은 위 표의 station_cross 변형을 쓴다.
# hanok_old_town(T68, ADR-141): 광화문·종로 = 변형 0(돌담길형). 을지로는 아직 결정 전이라 station_cross 그대로, 변형 1(한옥 골목)·2(혼합)는 배정 장소 없이 만들어 둠.
OFFICE_NEW_TEMPLATE = {"gwanghwamun": ("hanok_old_town", 0)}
# modern_cbd(T69, ADR-144): 세련된 도심 14곳. 변형 0 판교형(낮은 유리 사옥+목재 데크) / 1 초고층형(위쪽 차도+화강석 광장) / 2 지식산업센터형(셔틀 정류장+파란 띠).
# 광화문·종로(hanok_old_town)와 을지로(station_cross)는 여기 없다.
OFFICE_CBD = {
    "pangyo": 0, "magok": 0, "sangam": 0, "yeongtong": 0, "giheung": 0,
    "teheran": 1, "yeouido": 1, "samseong": 1, "jamsil": 1, "yongsan": 1, "seocho": 1,
    "gasan": 2, "guro": 2, "seongsu": 2,
}
# alley_market 을지로 변형(T70, ADR-147): 레트로 골목(인쇄소·공구상가 셔터, 노포 간판, 네온). 을지로만 쓴다(변형 3, 기존 골목 장소는 변형 0~2).
OFFICE_ALLEY = {"euljiro": EULJIRO_VARIANT}
SIGN_TEXT = {"pangyo": "판교 테크노밸리", "gasan": "가산 디지털단지", "guro": "구로 디지털단지"}
OFFICE_GROUPS = ("core", "it", "media", "gyeonggi")


def check_offices(region_codes: set[str]) -> None:
    ids = [o[0] for o in OFFICES]
    if len(ids) != len(set(ids)):
        raise SystemExit("오피스 지구 slug가 겹칩니다")
    for slug, label, region, group, _en, _aliases, _lat, _lon, variant in OFFICES:
        if region not in region_codes:
            raise SystemExit(f"오피스 지구 {slug}: 없는 지역 코드 {region}")
        if group not in OFFICE_GROUPS:
            raise SystemExit(f"오피스 지구 {slug}: 모르는 그룹 {group}")
        if not 0 <= variant < VARIANT_COUNT:
            raise SystemExit(f"오피스 지구 {slug}: station_cross 변형 {variant} 범위 밖(0~{VARIANT_COUNT - 1})")
    for slug, (template, variant) in OFFICE_NEW_TEMPLATE.items():
        if slug not in ids or template != "hanok_old_town" or not 0 <= variant < HANOK_VARIANT_COUNT:
            raise SystemExit(f"오피스 지구 새 템플릿 배정이 올바르지 않습니다: {slug} {template} {variant}")
    for slug, variant in OFFICE_ALLEY.items():
        if slug not in ids or slug in OFFICE_NEW_TEMPLATE or slug in OFFICE_CBD or variant != EULJIRO_VARIANT or not 0 <= variant < ALLEY_VARIANT_COUNT:
            raise SystemExit(f"오피스 지구 alley_market 배정이 올바르지 않습니다: {slug} {variant}")
    for slug, variant in OFFICE_CBD.items():
        if slug not in ids or slug in OFFICE_NEW_TEMPLATE or not 0 <= variant < MODERN_CBD_VARIANT_COUNT:
            raise SystemExit(f"오피스 지구 modern_cbd 배정이 올바르지 않습니다: {slug} {variant}")


# 역 장소(R18, ADR-114·120): tools/build_stations.py 가 만든 stations.json 307곳을 전부 subway_platform(변형 0 하나)으로 장소 목록에 올린다.
# 역삼역(stn-yeoksam)의 옛 손 데이터는 stations.json 값(같은 값)으로 대신했다.
STATIONS_JSON = Path(__file__).resolve().parent.parent / "server" / "app" / "regions" / "stations.json"


def load_stations() -> list[dict]:
    return json.loads(STATIONS_JSON.read_text(encoding="utf-8"))["stations"]


# ── station_cross 변형 배정 (R9, ADR-100) ─────────────────────────
# 변형 0~5는 tools/map_variants.py. 강남구는 0 고정, 나머지는 이웃(아래 ADJACENT)끼리 같은 변형이 되지 않게 1~5를 고르게 나눴다.
# 키는 구·시 slug(places id 의 'gu-'·'city-' 뒤). 역 장소는 소속 구·시가 아니라 0 이다(역 꾸밈은 3단계).
#
# R12(ADR-109·110): alley_market(주택가 골목·시장)으로 배정된 12곳은 변형 번호가 alley_market 변형(0~2, tools/map_variants.py)이다.
# R14(ADR-110·112): riverside_park(하천·공원)으로 배정된 16곳의 변형 번호는 riverside_park 변형(0~2, tools/map_variants.py)이다.
# 나머지(강남 포함 10곳)는 station_cross 변형이다(0~5).
ALLEY_MARKET_SLUGS = frozenset({
    "mapo", "jungnang", "dobong", "gangbuk", "seongbuk", "dongdaemun", "seodaemun", "eunpyeong", "gwanak",  # 서울 9
    "ansan", "gwangmyeong", "siheung",  # 경기 3
})


RIVERSIDE_PARK_SLUGS = frozenset({
    "gwangjin", "seongdong", "yangcheon", "geumcheon", "dongjak", "songpa", "gangdong", "gangseo", "nowon",  # 서울 9
    "yongin", "seongnam", "anyang", "gwacheon", "gunpo", "uiwang", "hanam",  # 경기 7
})


def template_of(slug: str) -> str:
    if slug in ALLEY_MARKET_SLUGS:
        return "alley_market"
    return "riverside_park" if slug in RIVERSIDE_PARK_SLUGS else "station_cross"


VARIANT_BY_SLUG = {
    "jongno": 1,
    "jung": 2,
    "yongsan": 3,
    "seongdong": 0,
    "gwangjin": 1,
    "dongdaemun": 0,
    "jungnang": 1,
    "seongbuk": 2,
    "gangbuk": 0,
    "dobong": 1,
    "nowon": 2,
    "eunpyeong": 0,
    "seodaemun": 1,
    "mapo": 2,
    "yangcheon": 1,
    "gangseo": 0,
    "guro": 1,
    "geumcheon": 2,
    "yeongdeungpo": 4,
    "dongjak": 2,
    "gwanak": 0,
    "seocho": 1,
    "gangnam": 0,
    "songpa": 2,
    "gangdong": 0,
    "suwon": 5,
    "yongin": 1,
    "seongnam": 0,
    "ansan": 0,
    "anyang": 0,
    "gwangmyeong": 2,
    "gwacheon": 1,
    "gunpo": 1,
    "uiwang": 2,
    "hanam": 1,
    "bucheon": 4,
    "siheung": 1,
}
# 이웃한 구·시(한 줄: 첫 이름 다음은 그 이름과 맞닿은 곳). 서울 25구 + 경기 12시 + 서울-경기 경계. 완벽한 지리표가 아니라 배정 검증용.
ADJACENT = """jongno jung seongbuk dongdaemun eunpyeong seodaemun
jung dongdaemun seongdong yongsan
yongsan seongdong dongjak seocho mapo
seongdong dongdaemun gwangjin gangnam
gwangjin dongdaemun jungnang gangdong songpa gangnam
dongdaemun jungnang seongbuk
jungnang seongbuk nowon
seongbuk gangbuk nowon
gangbuk dobong nowon
dobong nowon
eunpyeong seodaemun mapo
seodaemun mapo
mapo yeongdeungpo gangseo
yangcheon gangseo guro yeongdeungpo
gangseo guro
guro geumcheon yeongdeungpo
geumcheon gwanak
yeongdeungpo dongjak
dongjak gwanak seocho
gwanak seocho guro
seocho gangnam
gangnam songpa
songpa gangdong
suwon yongin seongnam uiwang gunpo ansan
yongin seongnam
seongnam hanam uiwang gwacheon gangnam seocho songpa
ansan siheung gunpo anyang
anyang gwacheon gunpo uiwang gwangmyeong siheung gwanak
gwangmyeong siheung bucheon guro geumcheon
gwacheon uiwang seocho gwanak
gunpo uiwang siheung
hanam gangdong songpa
bucheon siheung guro gangseo
"""


def adjacent_pairs() -> list[tuple[str, str]]:
    return [(a, b) for line in ADJACENT.strip().splitlines() for a, *bs in [line.split()] for b in bs]


def check_variants(slugs: list[str]) -> None:
    if set(VARIANT_BY_SLUG) != set(slugs):
        raise SystemExit(f"변형 배정표 구·시가 목록과 다릅니다: {sorted(set(VARIANT_BY_SLUG) ^ set(slugs))}")
    if not (ALLEY_MARKET_SLUGS | RIVERSIDE_PARK_SLUGS) <= set(slugs):
        raise SystemExit(f"템플릿 배정에 목록에 없는 구·시가 있습니다: {sorted((ALLEY_MARKET_SLUGS | RIVERSIDE_PARK_SLUGS) - set(slugs))}")
    if ALLEY_MARKET_SLUGS & RIVERSIDE_PARK_SLUGS:
        raise SystemExit(f"두 템플릿에 모두 배정된 곳이 있습니다: {sorted(ALLEY_MARKET_SLUGS & RIVERSIDE_PARK_SLUGS)}")
    if VARIANT_BY_SLUG["gangnam"] != 0 or template_of("gangnam") != "station_cross":
        raise SystemExit("강남구 광장은 station_cross 변형 0 이어야 합니다")
    for slug, v in VARIANT_BY_SLUG.items():
        limit = {"alley_market": ALLEY_VARIANT_COUNT, "riverside_park": PARK_VARIANT_COUNT}.get(template_of(slug), VARIANT_COUNT)
        if not 0 <= v < limit:
            raise SystemExit(f"{slug} 변형 {v} 이 {template_of(slug)} 변형 범위(0~{limit - 1})를 벗어납니다")
    for a, b in adjacent_pairs():
        if template_of(a) == template_of(b) and VARIANT_BY_SLUG[a] == VARIANT_BY_SLUG[b]:
            raise SystemExit(f"이웃한 {a}·{b} 가 같은 템플릿에서 같은 변형({VARIANT_BY_SLUG[a]})입니다")


def load_official_grid() -> dict[str, tuple[int, int]]:
    with KMA_CSV.open(encoding="utf-8", newline="") as f:
        return {r["level2"]: (int(r["nx"]), int(r["ny"])) for r in csv.DictReader(f)}


_WARNINGS: list[str] = []


def official(grid: dict, name: str, code: str, lat: float, lon: float) -> tuple[int, int]:
    if name not in grid:
        raise SystemExit(f"공식 격자표에 '{name}'({code}) 행이 없습니다: {KMA_CSV}")
    calc = latlon_to_grid(lat, lon)
    if calc != grid[name]:
        _WARNINGS.append(f"{code}: 계산 {calc} != 공식 {grid[name]} (공식 값 사용)")
    return grid[name]


def roman_admin(slug: str, suffix: str) -> str:
    """국어의 로마자 표기법 공식 행정구역 표기: 이름 첫 글자 대문자 + 하이픈 + 행정구역 단위(Gangnam-gu, Suwon-si).
    영문 slug가 곧 공식 표기의 이름 부분이라(jongno=Jongno, gwangmyeong=Gwangmyeong) 그대로 쓴다. 이름판 영문 줄이 읽는다(ADR-103)."""
    assert slug.isalpha() and slug.islower(), slug
    return f"{slug.capitalize()}-{suffix}"


def build() -> dict:
    grid = load_official_grid()
    check_variants([x[0] for x in SEOUL] + [x[0] for x in GYEONGGI])
    _WARNINGS.clear()
    regions: list[dict] = []
    places: list[dict] = []
    for slug, label, area, lat, lon in SEOUL:
        code = f"SEOUL_{slug.upper()}"
        nx, ny = official(grid, label, code, lat, lon)
        regions.append(
            {
                "code": code,
                "label": label,
                "group": "seoul",
                "living_area": area,
                "kma": {"nx": nx, "ny": ny, "name": label},
                "center": [lat, lon],
            }
        )
        places.append(
            {
                "id": f"gu-{slug}",
                "kind": "gu",
                "region": code,
                "label": label,
                "template": template_of(slug),
                "variant": VARIANT_BY_SLUG[slug],
                "sign": {"type": "gu", "text": label, "en": roman_admin(slug, "gu")},
            }
        )
    for slug, label, lat, lon, kma_name in GYEONGGI:
        code = f"GG_{slug.upper()}"
        nx, ny = official(grid, kma_name, code, lat, lon)
        regions.append(
            {
                "code": code,
                "label": label,
                "group": "gyeonggi",
                "living_area": None,
                "kma": {"nx": nx, "ny": ny, "name": kma_name},
                "center": [lat, lon],
            }
        )
        places.append(
            {
                "id": f"city-{slug}",
                "kind": "city",
                "region": code,
                "label": label,
                "template": template_of(slug),
                "variant": VARIANT_BY_SLUG[slug],
                "sign": {"type": "city", "text": label, "en": roman_admin(slug, "si")},
            }
        )
    check_offices({r["code"] for r in regions})
    for slug, label, region, group, en, aliases, lat, lon, variant in OFFICES:
        # 표지판 글자는 판 폭에 끊길 자리를 공백으로 둔다(클라이언트 splitAtBreak): 판교 테크노밸리, 가산 디지털단지
        sign_text = SIGN_TEXT.get(slug, label)
        template, variant = OFFICE_NEW_TEMPLATE.get(slug) or (("modern_cbd", OFFICE_CBD[slug]) if slug in OFFICE_CBD else ("alley_market", OFFICE_ALLEY[slug]) if slug in OFFICE_ALLEY else ("station_cross", variant))
        places.append(
            {
                "id": f"office-{slug}",
                "kind": "office",
                "region": region,
                "label": label,
                "template": template,
                "variant": variant,
                "sign": {"type": "gu", "text": sign_text, "en": en},
                "aliases": aliases,
                "lat": lat,
                "lon": lon,
                "office_group": group,
            }
        )
    for st in load_stations():
        place = {
            "id": st["id"],
            "kind": "station",
            "region": st["region"],
            "label": st["label"],
            "template": "subway_platform",
            "variant": 0,
            "sign": st["sign"],
        }
        if st["aliases"]:
            place["aliases"] = st["aliases"]
        places.append(place)
    return {"version": 1, "living_areas": LIVING_AREAS, "regions": regions, "places": places}


def render() -> str:
    return json.dumps(build(), ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    for w in _WARNINGS:
        print("경고:", w, file=sys.stderr)
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("OK" if same else "DIFFERENT")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT} ({len(build()['regions'])} regions)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

import importlib.util
import json
from pathlib import Path

import pytest

from app.regions import (
    DEFAULT_PLACE_ID,
    REGIONS_JSON,
    all_places,
    all_regions,
    get_place,
    get_region,
)

TOOL = Path(__file__).resolve().parents[3] / "tools" / "build_regions.py"


def _tool():
    spec = importlib.util.spec_from_file_location("build_regions", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_gangnam_grid_matches_config():
    from app.config import Settings

    r = get_region("SEOUL_GANGNAM")
    assert (r.nx, r.ny) == (61, 126)
    s = Settings()
    assert (r.nx, r.ny) == (s.KMA_NX, s.KMA_NY)


@pytest.mark.parametrize(
    "code,grid",
    [("SEOUL_JUNG", (60, 127)), ("SEOUL_SEOCHO", (61, 125)), ("SEOUL_SONGPA", (62, 126))],
)
def test_known_official_grids(code, grid):
    r = get_region(code)
    assert (r.nx, r.ny) == grid


def test_counts_and_groups():
    regions = all_regions()
    assert sum(r.group == "seoul" for r in regions) == 25
    assert sum(r.group == "gyeonggi" for r in regions) == 12
    assert len(regions) == 37


def test_no_duplicate_codes_or_place_ids():
    codes = [r.code for r in all_regions()]
    ids = [p.id for p in all_places()]
    assert len(codes) == len(set(codes))
    assert len(ids) == len(set(ids))


def test_every_place_region_exists_and_labels_nonempty():
    codes = {r.code for r in all_regions()}
    for p in all_places():
        assert p.region in codes
        assert p.label
    for r in all_regions():
        assert r.label


def test_living_areas_cover_all_25_gu():
    seoul = [r for r in all_regions() if r.group == "seoul"]
    assert all(r.living_area in {"downtown", "ne", "nw", "sw", "se"} for r in seoul)
    by = {a: sum(r.living_area == a for r in seoul) for a in {"downtown", "ne", "nw", "sw", "se"}}
    assert by == {"downtown": 3, "ne": 8, "nw": 3, "sw": 7, "se": 4}
    assert all(r.living_area is None for r in all_regions() if r.group == "gyeonggi")


def test_default_places_and_station():
    p = get_place(DEFAULT_PLACE_ID)
    assert p.region == "SEOUL_GANGNAM" and p.kind == "gu" and p.template == "station_cross"
    y = get_place("stn-yeoksam")
    assert y.kind == "station" and y.region == "SEOUL_GANGNAM"
    assert y.sign["lines"] == [{"id": "2", "label": "2"}]
    assert y.sign["main_line"] == "2" and y.sign["number"] == "221"
    assert get_place("nope") is None and get_region("nope") is None


def test_tool_output_is_byte_identical():
    assert _tool().render() == REGIONS_JSON.read_text(encoding="utf-8")
    assert _tool().render() == _tool().render()
    json.loads(REGIONS_JSON.read_text(encoding="utf-8"))


def _official():
    import csv

    csv_path = TOOL.parent / "third_party" / "kma_grid" / "grid_seoul_gyeonggi_260930.csv"
    with csv_path.open(encoding="utf-8", newline="") as f:
        return {r["level2"]: (int(r["nx"]), int(r["ny"])) for r in csv.DictReader(f)}


def test_all_regions_match_official_csv():
    grid = _official()
    for r in all_regions():
        assert r.kma_name in grid, r.code
        assert (r.nx, r.ny) == grid[r.kma_name], r.code


@pytest.mark.parametrize(
    "code,grid",
    [
        ("SEOUL_SEONGBUK", (61, 127)),
        ("SEOUL_GEUMCHEON", (59, 124)),
        ("SEOUL_DONGJAK", (59, 125)),
        ("GG_BUCHEON", (57, 125)),
        ("GG_YONGIN", (62, 120)),
        ("GG_SEONGNAM", (62, 123)),
        ("GG_ANSAN", (58, 121)),
        ("GG_SUWON", (61, 120)),
        ("GG_ANYANG", (59, 123)),
        ("SEOUL_GANGNAM", (61, 126)),
    ],
)
def test_adr092_grids(code, grid):
    r = get_region(code)
    assert (r.nx, r.ny) == grid


def test_places_have_no_own_grid():
    for p in all_places():
        assert "kma" not in p.sign and not hasattr(p, "nx")


ALLEY_PLACES = {
    "gu-mapo", "gu-jungnang", "gu-dobong", "gu-gangbuk", "gu-seongbuk", "gu-dongdaemun",
    "gu-seodaemun", "gu-eunpyeong", "gu-gwanak", "city-ansan", "city-gwangmyeong", "city-siheung",
}


PARK_PLACES = {
    "gu-gwangjin", "gu-seongdong", "gu-yangcheon", "gu-geumcheon", "gu-dongjak",
    "gu-songpa", "gu-gangdong", "gu-gangseo", "gu-nowon",
    "city-yongin", "city-seongnam", "city-anyang", "city-gwacheon",
    "city-gunpo", "city-uiwang", "city-hanam",
}


def test_template_assignment_is_the_confirmed_twelve_and_sixteen():
    """ADR-110: 골목 12곳·공원 16곳만 해당 템플릿이고 나머지는 station_cross(강남 변형 0)."""
    got = {p.id for p in all_places() if p.template == "alley_market"}
    assert got == ALLEY_PLACES | {"office-euljiro"}  # T70: 을지로
    assert {p.variant for p in all_places() if p.id in ALLEY_PLACES} <= {0, 1, 2}
    assert {p.id for p in all_places() if p.template == "riverside_park"} == PARK_PLACES
    others = ALLEY_PLACES | PARK_PLACES
    others |= {"office-gwanghwamun", "office-euljiro"}  # T68 hanok, T70 alley 변형 3
    others |= {f"office-{s}" for s in CBD_SLUGS}  # T69: 오피스 지구 14곳은 modern_cbd
    rest = {p.template for p in all_places() if p.kind != "station" and p.id not in others}
    assert rest == {"station_cross"}
    # R18(ADR-120)·R19: 서울 307곳 + 경기 12시 117곳, 역 424곳은 모두 지하 승강장(변형 0 하나)
    stations = [p for p in all_places() if p.kind == "station"]
    assert len(stations) == 424
    assert {(p.template, p.variant) for p in stations} == {("subway_platform", 0)}
    gangnam = get_place("gu-gangnam")
    assert (gangnam.template, gangnam.variant) == ("station_cross", 0)


def test_variants_in_range_and_neighbors_differ_within_template():
    """변형은 템플릿 범위 안(station 0~5, alley·park 0~2)이고 같은 템플릿 이웃끼리 다르다."""
    tool = _tool()
    by_id = {p.id: p for p in all_places()}

    def pid(slug):
        return by_id.get(f"gu-{slug}") or by_id[f"city-{slug}"]

    for p in all_places():
        if p.kind == "station":
            assert p.variant == 0  # 지하 승강장은 변형 하나
            continue
        three = ("alley_market", "riverside_park", "hanok_old_town", "modern_cbd")
        limit = 4 if p.template == "alley_market" else 3 if p.template in three else 6
        assert 0 <= p.variant < limit, p.id
    for a, b in tool.adjacent_pairs():
        pa, pb = pid(a), pid(b)
        if pa.template == pb.template:
            assert pa.variant != pb.variant, (a, b)


# 오피스 지구(T65, ADR-138)
# modern_cbd(T69, ADR-144): 변형 0 판교형 / 1 초고층형 / 2 지식산업센터형.
# 광화문·종로(hanok_old_town)·을지로(alley_market 변형 3)는 빠진다
CBD_VARIANT_OF = {
    "pangyo": 0, "magok": 0, "sangam": 0, "yeongtong": 0, "giheung": 0,
    "teheran": 1, "yeouido": 1, "samseong": 1, "jamsil": 1, "yongsan": 1, "seocho": 1,
    "gasan": 2, "guro": 2, "seongsu": 2,
}
CBD_SLUGS = list(CBD_VARIANT_OF)
OFFICE_IDS = [
    "teheran", "yeouido", "gwanghwamun", "euljiro", "pangyo", "gasan", "guro", "seongsu",
    "magok", "sangam", "yongsan", "samseong", "jamsil", "seocho", "yeongtong", "giheung",
]
# 상호(회사·건물·쇼핑몰·전시장)는 표시명·별칭·표지판 어디에도 쓰지 않는다
BRAND_WORDS = [
    "코엑스", "롯데", "현대", "네이버", "카카오", "스타필드", "타임스퀘어", "IFC",
    "아이에프씨", "트윈타워", "쿠팡", "구글", "삼성전자", "SK", "LG", "NC",
    "엔씨", "넥슨", "우아한",
]


def test_sixteen_office_places_exist_and_use_valid_regions():
    offices = [p for p in all_places() if p.kind == "office"]
    assert sorted(p.id for p in offices) == sorted(f"office-{s}" for s in OFFICE_IDS)
    codes = {r.code for r in all_regions()}
    assert len(all_regions()) == 37  # 새 기상청 지역은 만들지 않는다
    assert len(all_places()) == 461 + 16
    for p in offices:
        assert p.region in codes and 0 <= p.variant < 6
        # T68(ADR-141): 광화문·종로 hanok_old_town 변형 0, T69(ADR-144): 14곳 modern_cbd,
        # T70(ADR-147): 을지로 alley_market 변형 3
        slug = p.id.removeprefix("office-")
        if slug == "gwanghwamun":
            expect = ("hanok_old_town", 0)
        elif slug == "euljiro":
            expect = ("alley_market", 3)
        elif slug in CBD_VARIANT_OF:
            expect = ("modern_cbd", CBD_VARIANT_OF[slug])
        else:
            expect = ("station_cross", p.variant)
        assert (p.template, p.variant) == expect, p.id
        assert p.office_group in {"core", "it", "media", "gyeonggi"}
        assert 37.0 < p.lat < 37.7 and 126.7 < p.lon < 127.3
        # 표지판 글자는 줄바꿈용 공백만 표시명과 다를 수 있다
        assert p.sign["en"] and p.sign["text"].replace(" ", "") == p.label.replace(" ", "")
    assert get_place("office-pangyo").region == "GG_SEONGNAM"
    assert get_place("office-gasan").region == "SEOUL_GEUMCHEON"


def test_office_texts_have_no_brand_names():
    for p in (p for p in all_places() if p.kind == "office"):
        texts = [p.label, p.sign["text"], p.sign["en"], *p.aliases]
        for t in texts:
            for w in BRAND_WORDS:
                assert w.lower() not in t.lower(), (p.id, t, w)

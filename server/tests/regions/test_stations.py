"""서울 역 장소 데이터(stations.json) 검증. R15, ADR-114~117. 원본 xlsx 없이 돈다."""
import importlib.util
import json
from pathlib import Path

import pytest

from app.regions import all_places, all_regions, get_place

STATIONS_JSON = Path(__file__).resolve().parents[2] / "app" / "regions" / "stations.json"
TOOL = Path(__file__).resolve().parents[3] / "tools" / "build_stations.py"
DATA = json.loads(STATIONS_JSON.read_text(encoding="utf-8"))
STATIONS = {s["label"]: s for s in DATA["stations"]}


def _line_ids(s):
    return [x["id"] for x in s["sign"]["lines"]]


def test_count_and_unique_ids():
    assert 280 <= len(DATA["stations"]) <= 340
    ids = [s["id"] for s in DATA["stations"]]
    assert len(ids) == len(set(ids))
    assert len(STATIONS) == len(DATA["stations"])  # 이름도 유일(이름 기준 1곳)
    assert all(i.startswith("stn-") and i == i.lower() for i in ids)
    assert all(i[4:].replace("-", "").isalnum() for i in ids)


def test_regions_are_existing_seoul_gu_and_all_25_have_station():
    seoul = {r.code for r in all_regions() if r.group == "seoul"}
    used = {s["region"] for s in DATA["stations"]}
    assert used <= seoul
    assert used == seoul  # 25구 모두 역이 1곳 이상


@pytest.mark.parametrize(
    "name,lines,main,number,region",
    [
        ("역삼", ["2"], "2", "221", "SEOUL_GANGNAM"),
        ("강남", ["2", "신분당"], "2", "222", "SEOUL_GANGNAM"),
        ("사당", ["2", "4"], "2", "226", "SEOUL_DONGJAK"),
        ("동대문역사문화공원", ["2", "4", "5"], "2", "205", "SEOUL_JUNG"),
        # 6호선·경의중앙선 주소 은평구 2 : 공항철도 마포구 1
        ("디지털미디어시티", ["6", "공항철도", "경의중앙"], "6", "618", "SEOUL_EUNPYEONG"),
        # GU_FIX 예외(소재지 용산구)
        ("서울역", ["1", "4", "공항철도", "경의중앙"], "1", "133", "SEOUL_YONGSAN"),
        ("이수", ["4", "7"], "7", "736", "SEOUL_DONGJAK"),
    ],
)
def test_sample_stations(name, lines, main, number, region):
    s = STATIONS[name]
    assert _line_ids(s) == lines and s["region"] == region
    assert s["sign"]["main_line"] == main and s["sign"]["number"] == number


def test_roman_and_aliases():
    assert STATIONS["역삼"]["sign"]["roman"] == "Yeoksam"
    assert STATIONS["역삼"]["id"] == "stn-yeoksam"
    assert STATIONS["동대문역사문화공원"]["aliases"] == ["DDP"]
    # 이수/총신대입구는 1곳
    assert "총신대입구" not in STATIONS and STATIONS["이수"]["aliases"] == ["총신대입구"]
    assert STATIONS["새절"]["aliases"] == []  # '신사'는 다른 역 이름이라 별칭에서 뺐다
    for s in DATA["stations"]:
        assert not set(s["aliases"]) & set(STATIONS)  # 별칭이 다른 역 이름과 겹치지 않는다
        assert "(" not in s["label"] and "(" not in s["sign"]["roman"]


@pytest.mark.parametrize(
    "name,prev,next_",
    [
        ("역삼", "강남", "선릉"),  # 2호선은 내선순환 방향(번호 감소)이 이전→다음
        ("시청", "종각", "서울역"),  # 대표 노선은 1호선(132) — 2호선 순환 이음매는 충정로로 확인
        ("충정로", "시청", "아현"),
        ("용답", "성수", "신답"),  # 성수지선
        ("도림천", "신도림", "양천구청"),  # 신정지선
        ("마천", "거여", None),  # 5호선 마천지선
        ("둔촌동", "강동", "올림픽공원"),
        ("구산", "연신내", "응암"),  # 6호선 응암순환
        ("새절", "응암", "증산"),
        ("천왕", "광명사거리", "온수"),  # 7호선(서울 밖 이웃도 원본 전국 행으로 채운다)
        ("서울숲", "왕십리", "압구정로데오"),  # 수인분당선 번호 비연속
        ("한티", "선릉", "도곡"),
        ("가좌", "디지털미디어시티", "홍대입구"),  # 경의중앙선
        ("독산", "가산디지털단지", "금천구청"),  # 1호선 코레일 구간 번호 순서가 실제와 다름
        ("구일", "구로", "개봉"),
        ("서울역", "시청", "남영"),
        ("개화", None, "김포공항"),
        ("북한산우이", None, "솔밭공원"),
    ],
)
def test_neighbors(name, prev, next_):
    s = STATIONS.get(name)
    assert (s["sign"]["prev"], s["sign"]["next"]) == (prev, next_)


def test_neighbors_are_same_line_adjacent_and_not_self():
    for s in DATA["stations"]:
        sg = s["sign"]
        assert sg["prev"] != s["label"] and sg["next"] != s["label"]
        assert sg["prev"] or sg["next"]
        assert sg["main_line"] in _line_ids(s)
        # 이웃이 우리 표의 역이면 그 역도 같은 대표 노선 번호를 가진다(공유 선로 이웃)
        for nb in (sg["prev"], sg["next"]):
            # 까치산은 실제 2호선 신정지선 종점이나 원본에 2호선 행이 없다(10-regions §14.7)
            if nb in STATIONS and (s["label"], nb) != ("신정네거리", "까치산"):
                assert sg["main_line"] in STATIONS[nb]["line_numbers"], (s["label"], nb)


def test_number_rules():
    assert STATIONS["용답"]["sign"]["number"] == "211-1"
    assert STATIONS["신논현"]["line_numbers"]["9"] == "925"
    assert STATIONS["양재시민의숲"]["sign"]["number"] == "D09"
    assert STATIONS["남영"]["sign"]["number"] is None  # 코레일 일련번호는 표지 번호가 아니라 비움
    assert STATIONS["김포공항"]["line_numbers"]["9"] == "902"


def test_yeoksam_matches_hand_written_place():
    """regions.json의 손으로 넣은 stn-yeoksam과 생성 결과가 같다(나중에 교체해도 화면 불변)."""
    hand = get_place("stn-yeoksam")
    gen = STATIONS["역삼"]
    assert gen["id"] == hand.id and gen["region"] == hand.region and gen["label"] == hand.label
    for k in ("name", "roman", "main_line", "number", "prev", "next"):
        assert gen["sign"][k] == hand.sign[k]
    assert [x["id"] for x in gen["sign"]["lines"]] == [x["id"] for x in hand.sign["lines"]]


def test_all_stations_are_exposed_as_subway_platform_places():
    """R18: stations.json 307곳이 장소 목록에 그대로(이름·구·이웃·별칭) 올라간다."""
    placed = {p.id: p for p in all_places() if p.kind == "station"}
    assert set(placed) == {s["id"] for s in DATA["stations"]}
    for s in DATA["stations"]:
        p = placed[s["id"]]
        assert (p.region, p.label, p.sign) == (s["region"], s["label"], s["sign"])
        assert (p.template, p.variant) == ("subway_platform", 0)
        assert list(p.aliases) == s["aliases"]
    assert list(placed["stn-yeoksam"].sign["lines"]) == [{"id": "2", "label": "2"}]


def test_source_metadata_and_tool_is_deterministic():
    assert DATA["source"]["date_max"] >= "2026-06-01" and DATA["source"]["seoul_rows"] == 407
    spec = importlib.util.spec_from_file_location("build_stations", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not mod.SRC.exists():
        pytest.skip("원본 xlsx 없음(커밋 대상 아님)")
    assert mod.render() == mod.render() == STATIONS_JSON.read_text(encoding="utf-8")

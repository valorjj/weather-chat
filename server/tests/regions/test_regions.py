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

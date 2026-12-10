"""alley_market(주택가 골목·시장, R12) 맵: 공통 규칙, 차도 연출 없음, 슬롯이 강남과 같은지."""

import json
from collections import deque

import pytest

from app.config import Settings
from app.regions import all_places
from app.room.hub import DEFAULT_TEMPLATE, load_template_maps, template_map_path
from app.room.tilemap import TilemapError, check_common_rules, load_tilemap, parse_tilemap

SETTINGS = Settings(_env_file=None)
TEMPLATE = "alley_market"
VARIANTS = [0, 1, 2, 3]  # 3 = 을지로 레트로 골목(T70, ADR-147, tools/build_euljiro.py)
SLOT_TYPES = ("spawn", "board", "prop_stand", "billboard", "place_sign")


def _raw(template, variant):
    return json.loads(template_map_path(template, variant, SETTINGS).read_text(encoding="utf-8"))


def _objects(raw):
    return next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]


def _layer(raw, name):
    return next(layer for layer in raw["layers"] if layer["name"] == name)["data"]


def test_paths_and_places_use_all_variants():
    for v in VARIANTS:
        assert template_map_path(TEMPLATE, v, SETTINGS).name == f"alley_market_v{v}.json"
    assert {p.variant for p in all_places() if p.template == TEMPLATE} == set(VARIANTS)
    # 맵 파일이 없는 알 수 없는 템플릿은 강남 맵으로 대신한다
    assert template_map_path("no_such_template", 0, SETTINGS) == SETTINGS.MAP_PATH


@pytest.mark.parametrize("variant", VARIANTS)
def test_common_rules_and_reachability(variant):
    m = load_tilemap(template_map_path(TEMPLATE, variant, SETTINGS))
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.prop_stands()) == 6
    assert len(m.benches) == 8  # 긴 벤치 4칸 x 2
    seen, q = {m.spawns[0]}, deque([m.spawns[0]])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    assert all(s in seen for s in m.spawns)
    # 벤치 앞 칸(앉는 자리)이 모두 걸어서 닿는다
    assert all((bx, by + 1) in seen and m.can_sit_at(bx, by + 1) for bx, by in m.benches)
    # 담장(좌·우·아래 가장자리)과 외벽 줄(0~3행)은 통과 불가
    assert all(not m.is_walkable(0, y) and not m.is_walkable(29, y) for y in range(20))
    assert all(not m.is_walkable(x, 19) and not m.is_walkable(x, 3) for x in range(30))


@pytest.mark.parametrize("variant", VARIANTS)
def test_no_road_features_so_no_bus_taxi_or_signals(variant):
    """ADR-088: 차도 오브젝트와 택시·신호등 그림이 없으면 버스·택시·신호등이 안 나온다."""
    raw = _raw(TEMPLATE, variant)
    objs = _objects(raw)
    assert not [o for o in objs if o["type"] in ("bus_lane", "crosswalk", "taxi_bay")]
    assert not [o for o in objs if o["name"] in ("taxi", "taxi_sign", "traffic_light", "bus_stop")]


@pytest.mark.parametrize("variant", VARIANTS)
def test_stage_slots_match_gangnam_and_variants_share_ground(variant):
    base, cur = _raw(DEFAULT_TEMPLATE, 0), _raw(TEMPLATE, variant)

    def slots(raw):
        objs = [o for o in _objects(raw) if o["type"] in SLOT_TYPES]
        return [{k: v for k, v in o.items() if k != "id"} for o in objs]

    assert slots(cur) == slots(base)  # 스폰·전광판·이름판 슬롯·소품 거치대·board 가 강남과 같다
    assert _layer(cur, "ground") == _layer(_raw(TEMPLATE, 0), "ground")  # 바닥은 변형끼리 같다
    assert cur["tilesets"][0]["name"] == "alley_tiles"


@pytest.mark.parametrize("variant", VARIANTS)
def test_place_sign_slot_hides_no_decor(variant):
    """이름판 슬롯을 가리는 장식이 없다(외벽 줄·바닥 띠·담장은 제외)."""
    raw = _raw(TEMPLATE, variant)
    slot = next(o for o in _objects(raw) if o["type"] == "place_sign")
    sx0, sy0, sx1, sy1 = slot["x"], slot["y"], slot["x"] + slot["width"], slot["y"] + slot["height"]
    for o in _objects(raw):
        flat = ("alley_row", "alley_foot", "alley_walls")
        if o["type"] != "decor_image" or o["name"].startswith(flat):
            continue
        x0, y0, x1, y1 = o["x"], o["y"], o["x"] + o["width"], o["y"] + o["height"]
        apart = x1 <= sx0 or x0 >= sx1 or y1 <= sy0 or y0 >= sy1
        assert apart, f"{o['name']} 가 이름판 슬롯과 겹침"


@pytest.mark.parametrize("variant", VARIANTS)
def test_decor_files_exist(variant):
    decor = SETTINGS.MAP_PATH.parent.parent / "decor"
    names = {o["name"] for o in _objects(_raw(TEMPLATE, variant)) if o["type"] == "decor_image"}
    assert f"alley_row_v{variant}" in names
    for n in names:
        assert (decor / f"{n}.png").exists(), n
    assert (SETTINGS.MAP_PATH.parent.parent / "tiles" / "alley_tiles.png").exists()


def test_hub_loads_each_places_map_and_variants_differ():
    keys = {(p.template, p.variant) for p in all_places()}
    maps = load_template_maps(keys, SETTINGS)
    blocked = [maps[(TEMPLATE, v)].blocked for v in VARIANTS]
    assert all(a != b for a, b in zip(blocked, blocked[1:], strict=False))
    assert maps[(TEMPLATE, 0)] is not maps[(DEFAULT_TEMPLATE, 0)]


def test_rule_violation_fails_check():
    raw = _raw(TEMPLATE, 0)
    col = next(layer for layer in raw["layers"] if layer["name"] == "collision")
    for y in range(20):  # 세로 벽으로 스폰을 둘로 가른다
        col["data"][y * 30 + 13] = 1
        col["data"][y * 30 + 12] = 1
    with pytest.raises(TilemapError):
        check_common_rules(parse_tilemap(raw))


def test_euljiro_variant_seats_reachable_and_existing_variants_untouched():
    """T70: 을지로 변형(3) 포장마차 테이블(eul_table)은 앉는 자리, 스폰에서 BFS 로 모두 간다."""
    from app.room.tilemap import SEAT_DECOR

    assert "eul_table" in SEAT_DECOR
    raw = _raw(TEMPLATE, 3)
    tables = [o for o in _objects(raw) if o["name"] == "eul_table"]
    assert len(tables) == 2 and all((o["width"], o["height"]) == (64, 32) for o in tables)
    m = load_tilemap(template_map_path(TEMPLATE, 3, SETTINGS))
    assert len(m.benches) == 8  # 테이블 세트 4칸 x 2
    seen, q = {m.spawns[0]}, deque([m.spawns[0]])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    seats = [(bx, by + 1) for bx, by in m.benches]
    assert seats and all(s in seen and m.can_sit_at(*s) for s in seats)
    # 변형 3 의 맵 이름은 기존 변형 파일과 겹치지 않고, 기존 변형 0~2 에는 포장마차 소품이 없다
    for v in (0, 1, 2):
        assert not [o for o in _objects(_raw(TEMPLATE, v)) if o["name"].startswith("eul_")]

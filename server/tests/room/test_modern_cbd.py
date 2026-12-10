"""modern_cbd(세련된 도심 오피스 지구, T69, ADR-144) 맵.

공통 규칙, 벤치 앉는 칸 BFS 도달, B 위쪽 차도 통행 불가·차선, 슬롯.
"""

import json
import struct
from collections import deque

import pytest

from app.config import Settings
from app.regions import all_places
from app.room.hub import DEFAULT_TEMPLATE, load_template_maps, template_map_path
from app.room.tilemap import TilemapError, check_common_rules, load_tilemap, parse_tilemap

SETTINGS = Settings(_env_file=None)
TEMPLATE = "modern_cbd"
VARIANTS = [0, 1, 2]
BENCHES = {0: 12, 1: 8, 2: 12}  # 긴 벤치 4칸 x 3 / x 2 / (x 2 + 셔틀 정류장 의자 4칸)
SLOT_TYPES = ("spawn", "billboard", "place_sign")
GROUND_DECOR = ("cbd_wall", "cbd_ground")


def _raw(template, variant):
    return json.loads(template_map_path(template, variant, SETTINGS).read_text(encoding="utf-8"))


def _objects(raw):
    return next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]


def _layer(raw, name):
    return next(layer for layer in raw["layers"] if layer["name"] == name)["data"]


def _reach(m):
    seen, q = {m.spawns[0]}, deque([m.spawns[0]])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def test_paths_and_places_use_all_variants():
    for v in VARIANTS:
        assert template_map_path(TEMPLATE, v, SETTINGS).name == f"modern_cbd_v{v}.json"
    placed = [p for p in all_places() if p.template == TEMPLATE]
    assert {p.variant for p in placed} == set(VARIANTS)
    assert len(placed) == 14  # 광화문·종로(hanok_old_town)와 을지로(station_cross)는 빠진다
    assert not {"office-gwanghwamun", "office-euljiro"} & {p.id for p in placed}


@pytest.mark.parametrize("variant", VARIANTS)
def test_common_rules_and_every_bench_seat_reachable_from_spawn(variant):
    m = load_tilemap(template_map_path(TEMPLATE, variant, SETTINGS))
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.prop_stands()) == 6
    assert len(m.benches) == BENCHES[variant]
    seen = _reach(m)
    assert all(s in seen for s in m.spawns)
    # 모든 벤치의 앉는 칸(벤치 바로 아래 칸)에 스폰에서 걸어 닿고 앉을 수 있다
    assert all((bx, by + 1) in seen and m.can_sit_at(bx, by + 1) for bx, by in m.benches)
    # 게시판·거치대 칸도 걸을 수 있다
    assert m.is_walkable(*m.board_tile())
    assert all(m.is_walkable(*t) for t in m.prop_stands().values())
    # 가장자리·외벽(0~4행)은 통과 불가, 바닥 첫 줄(5행, B는 7행)은 걸을 수 있다
    assert all(not m.is_walkable(0, y) and not m.is_walkable(29, y) for y in range(20))
    assert all(not m.is_walkable(x, 19) for x in range(30))
    assert all(not m.is_walkable(x, y) for x in range(30) for y in range(5))
    assert m.is_walkable(14, 7) and m.is_walkable(13, 18)


def test_b_top_road_is_blocked_and_has_one_west_lane_with_taxis():
    raw = _raw(TEMPLATE, 1)
    m = load_tilemap(template_map_path(TEMPLATE, 1, SETTINGS))
    # 차도(y 80~112)는 걸을 수 없다
    assert all(not m.is_walkable(x, y) for x in range(30) for y in (5, 6))
    lanes = [o for o in _objects(raw) if o["type"] == "bus_lane"]
    assert len(lanes) == 1
    lane = lanes[0]
    assert (lane["x"], lane["y"], lane["width"], lane["height"]) == (0, 80, 480, 32)
    props = {p["name"]: p["value"] for p in lane["properties"]}
    assert props["dir"] == -1 and props["speed"] > 0 and 0 < props["gap_min"] <= props["gap_max"]
    assert props["taxi_every"] >= 2  # N번째마다 택시
    # 횡단보도·택시 베이·신호등은 없다(차가 신호 없이 흐른다)
    assert not [o for o in _objects(raw) if o["type"] in ("crosswalk", "taxi_bay")]
    assert not [o for o in _objects(raw) if o["name"] in ("taxi", "taxi_sign", "traffic_light")]
    # 게시판·거치대는 차도 아래 7행
    assert m.board_tile() == (14, 7) and all(t[1] == 7 for t in m.prop_stands().values())


@pytest.mark.parametrize("variant", [0, 2])
def test_a_and_c_have_no_road_features(variant):
    objs = _objects(_raw(TEMPLATE, variant))
    assert not [o for o in objs if o["type"] in ("bus_lane", "crosswalk", "taxi_bay")]
    assert not [o for o in objs if o["name"] in ("taxi", "taxi_sign", "traffic_light")]
    m = load_tilemap(template_map_path(TEMPLATE, variant, SETTINGS))
    assert m.is_walkable(13, 5) and m.board_tile() == (14, 5)


def test_c_has_shuttle_stop_seat_and_a_c_stage_slots_match_gangnam():
    base = _raw(DEFAULT_TEMPLATE, 0)

    def slots(raw, types):
        objs = [o for o in _objects(raw) if o["type"] in types]
        return [{k: v for k, v in o.items() if k != "id"} for o in objs]

    assert [o for o in _objects(_raw(TEMPLATE, 2)) if o["name"] == "bus_stop"]
    for v in VARIANTS:
        cur = _raw(TEMPLATE, v)
        # 스폰·전광판·이름판 슬롯이 강남과 같다
        assert slots(cur, SLOT_TYPES) == slots(base, SLOT_TYPES)
        # 바닥 타일은 변형끼리 같다
        assert _layer(cur, "ground") == _layer(_raw(TEMPLATE, 0), "ground")
        assert cur["tilesets"][0]["name"] == "cbd_tiles"
    for v in (0, 2):
        kinds = ("board", "prop_stand")
        assert slots(_raw(TEMPLATE, v), kinds) == slots(base, kinds)


@pytest.mark.parametrize("variant", VARIANTS)
def test_place_sign_slot_hides_no_decor(variant):
    """이름판 슬롯을 가리는 장식이 없다(외벽·바닥에 깔리는 그림은 제외)."""
    raw = _raw(TEMPLATE, variant)
    slot = next(o for o in _objects(raw) if o["type"] == "place_sign")
    sx0, sy0, sx1, sy1 = slot["x"], slot["y"], slot["x"] + slot["width"], slot["y"] + slot["height"]
    for o in _objects(raw):
        if o["type"] != "decor_image" or o["name"].startswith(GROUND_DECOR):
            continue
        x0, y0, x1, y1 = o["x"], o["y"], o["x"] + o["width"], o["y"] + o["height"]
        apart = x1 <= sx0 or x0 >= sx1 or y1 <= sy0 or y0 >= sy1
        assert apart, f"{o['name']} 가 이름판 슬롯과 겹침"


@pytest.mark.parametrize("variant", VARIANTS)
def test_decor_files_exist_with_matching_sizes(variant):
    root = SETTINGS.MAP_PATH.parent.parent
    objs = [o for o in _objects(_raw(TEMPLATE, variant)) if o["type"] == "decor_image"]
    names = {o["name"] for o in objs}
    assert {f"cbd_wall_v{variant}", f"cbd_ground_v{variant}"} <= names
    for o in objs:
        png = (root / "decor" / f"{o['name']}.png").read_bytes()
        assert struct.unpack(">II", png[16:24]) == (o["width"], o["height"]), o["name"]
    assert (root / "tiles" / "cbd_tiles.png").exists()
    wall = next(o for o in objs if o["name"].startswith("cbd_wall"))
    # 외벽은 이름판(깊이 66.5)보다 뒤여야 해서 480x64
    assert (wall["x"], wall["y"], wall["width"], wall["height"]) == (0, 0, 480, 64)


def test_hub_loads_each_places_map_and_variants_differ():
    keys = {(p.template, p.variant) for p in all_places()}
    maps = load_template_maps(keys, SETTINGS)
    assert maps[(TEMPLATE, 0)].blocked != maps[(TEMPLATE, 1)].blocked != maps[(TEMPLATE, 2)].blocked
    assert maps[(TEMPLATE, 0)] is not maps[(DEFAULT_TEMPLATE, 0)]


def test_rule_violation_fails_check():
    raw = _raw(TEMPLATE, 0)
    col = next(layer for layer in raw["layers"] if layer["name"] == "collision")
    for y in range(20):  # 세로 벽으로 스폰을 둘로 가른다
        col["data"][y * 30 + 13] = 1
        col["data"][y * 30 + 12] = 1
    with pytest.raises(TilemapError):
        check_common_rules(parse_tilemap(raw))

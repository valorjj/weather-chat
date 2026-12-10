"""subway_platform(지하 승강장, R18, ADR-120·122) 맵 규칙."""

import json
from collections import deque

import pytest

from app.config import Settings
from app.regions import all_places
from app.room.hub import DEFAULT_TEMPLATE, load_template_maps, template_map_path
from app.room.tilemap import TilemapError, check_common_rules, load_tilemap, parse_tilemap

SETTINGS = Settings(_env_file=None)
TEMPLATE = "subway_platform"
SLOT_TYPES = ("spawn", "board", "prop_stand", "billboard")


def _raw():
    return json.loads(template_map_path(TEMPLATE, 0, SETTINGS).read_text(encoding="utf-8"))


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


def test_all_stations_use_variant_zero_and_the_map_file():
    assert template_map_path(TEMPLATE, 0, SETTINGS).name == "subway_platform_v0.json"
    st = [p for p in all_places() if p.kind == "station"]
    assert len(st) == 424 and {(p.template, p.variant) for p in st} == {(TEMPLATE, 0)}


def test_common_rules_and_reachability():
    m = load_tilemap(template_map_path(TEMPLATE, 0, SETTINGS))
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.prop_stands()) == 6
    seen = _reach(m)
    assert all(s in seen for s in m.spawns)
    # 벤치 6개 x 4칸: 모든 벤치 앞 칸이 스폰에서 BFS 로 닿고 앉을 수 있다
    assert len(m.benches) == 24
    assert all((bx, by + 1) in seen for bx, by in m.benches)
    assert all(m.can_sit_at(bx, by + 1) for bx, by in m.benches)
    # 위 4줄(벽·스크린도어)·좌우·아래 가장자리는 통과 불가, 점자블록 줄 바로 아래(4행)부터 걷는다
    assert all(not m.is_walkable(x, y) for x in range(30) for y in range(4))
    assert all(not m.is_walkable(0, y) and not m.is_walkable(29, y) for y in range(20))
    assert all(not m.is_walkable(x, 19) for x in range(30))
    assert m.is_walkable(14, 4) and m.is_walkable(1, 11)
    # 게시판·거치대 옆 칸
    assert (14, 5) in seen


def test_six_benches_spaced_by_at_least_one_tile_and_no_pillars():
    raw = _raw()
    objs = _objects(raw)
    benches = sorted((o["y"] // 16, o["x"] // 16) for o in objs if o["name"] == "bench")
    assert len(benches) == 6
    assert sum(1 for y, _ in benches if y == 11) == 4  # 기둥 자리였던 가운데 줄
    assert sum(1 for y, _ in benches if y == 15) == 2  # 기존 아래 2개
    by_row: dict[int, list[int]] = {}
    for y, x in benches:
        by_row.setdefault(y, []).append(x)
    for xs in by_row.values():
        for a, b in zip(xs, xs[1:], strict=False):
            assert b - (a + 4) >= 1, "벤치 사이는 한 칸 이상 띄운다"
    assert not [o for o in objs if "pillar" in o["name"]]  # 바닥 기둥은 없다(ADR-122)
    props = [o["name"] for o in objs if o["name"] in ("vending", "trash_bin")]
    assert props == ["vending", "trash_bin"]  # 자판기 1·쓰레기통 1


def test_entrance_sign_blocks_only_its_base_row():
    raw = _raw()
    sign = next(o for o in _objects(raw) if o["type"] == "entrance_sign")
    assert (sign["x"], sign["y"], sign["width"], sign["height"]) == (32, 96, 48, 96)
    col = _layer(raw, "collision")
    base_row = (sign["y"] + sign["height"]) // 16 - 1
    xs = range(sign["x"] // 16, (sign["x"] + sign["width"]) // 16)
    tiles = [(x, y) for y in range(4, 19) for x in xs if col[y * 30 + x]]
    assert tiles == [(x, base_row) for x in (2, 3, 4)]  # 밑동 줄만 막힌다
    assert sign["x"] >= 32 and sign["x"] < 16 * 4  # 왼쪽 벽 가까이


def test_no_road_features_so_no_bus_taxi_or_signals():
    """ADR-088: 차도 오브젝트와 택시·신호등 그림이 없으면 버스·택시·신호등이 안 나온다."""
    objs = _objects(_raw())
    assert not [o for o in objs if o["type"] in ("bus_lane", "crosswalk", "taxi_bay")]
    banned = ("taxi", "taxi_sign", "traffic_light", "bus_stop", "streetlight")
    assert not [o for o in objs if o["name"] in banned]


def test_stage_slots_match_gangnam_except_the_wider_place_sign_slot():
    cur = _raw()
    base = json.loads(template_map_path(DEFAULT_TEMPLATE, 0, SETTINGS).read_text(encoding="utf-8"))

    def slots(raw, types=SLOT_TYPES):
        objs = [o for o in _objects(raw) if o["type"] in types]
        return [{k: v for k, v in o.items() if k != "id"} for o in objs]

    def of(raw, t):
        return [o for o in slots(raw) if o["type"] == t]

    # 전광판은 강남과 같은 자리, 거치대 6곳 이름이 같고 스폰은 8곳 줄 y=288
    assert of(cur, "billboard") == of(base, "billboard")
    names = lambda raw: sorted(o["name"] for o in of(raw, "prop_stand"))  # noqa: E731
    assert names(cur) == names(base)
    assert {o["y"] for o in of(cur, "spawn")} == {288}
    # 이름판 슬롯은 양옆 띠(244폭)가 들어가게 넓다. 전광판과 겹치지 않는다
    sign = next(o for o in _objects(cur) if o["type"] == "place_sign")
    bill = next(o for o in _objects(cur) if o["type"] == "billboard")
    assert sign["width"] >= 244 and sign["x"] + sign["width"] <= bill["x"]
    assert (bill["x"], bill["y"], bill["width"], bill["height"]) == (362, 2, 116, 36)
    assert cur["tilesets"][0]["name"] == "subway_tiles"


def test_decor_files_exist():
    base = SETTINGS.MAP_PATH.parent.parent
    names = {o["name"] for o in _objects(_raw()) if o["type"] == "decor_image"}
    assert "subway_shell" in names
    for n in names:
        assert (base / "decor" / f"{n}.png").exists(), n
    assert (base / "tiles" / "subway_tiles.png").exists()


def test_hub_loads_the_map_and_it_differs_from_gangnam():
    keys = {(p.template, p.variant) for p in all_places()}
    maps = load_template_maps(keys, SETTINGS)
    assert maps[(TEMPLATE, 0)] is not maps[(DEFAULT_TEMPLATE, 0)]
    assert maps[(TEMPLATE, 0)].blocked != maps[(DEFAULT_TEMPLATE, 0)].blocked


def test_rule_violation_fails_check():
    raw = _raw()
    col = next(layer for layer in raw["layers"] if layer["name"] == "collision")
    for y in range(20):  # 세로 벽으로 스폰을 둘로 가른다
        col["data"][y * 30 + 13] = 1
        col["data"][y * 30 + 12] = 1
    with pytest.raises(TilemapError):
        check_common_rules(parse_tilemap(raw))

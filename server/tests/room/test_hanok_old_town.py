"""hanok_old_town(옛스러운 광화문·종로, T68) 맵.

공통 규칙, 차도 연출 없음, 담·가장자리 통행 불가, 돌 벤치 앉기, 슬롯 동일.
"""

import json
from collections import deque

import pytest

from app.config import Settings
from app.regions import all_places, get_place
from app.room.hub import DEFAULT_TEMPLATE, load_template_maps, template_map_path
from app.room.tilemap import (
    SEAT_DECOR,
    TilemapError,
    check_common_rules,
    load_tilemap,
    parse_tilemap,
)

SETTINGS = Settings(_env_file=None)
TEMPLATE = "hanok_old_town"
VARIANTS = [0, 1, 2]
SLOT_TYPES = ("spawn", "board", "prop_stand", "billboard", "place_sign")
# 외벽 띠·밤 덧그림·바닥 그림은 충돌·겹침 검사에서 뺀다
FLAT = ("hanok_wall", "hanok_glow", "hanok_ground")


def _raw(template, variant):
    return json.loads(template_map_path(template, variant, SETTINGS).read_text(encoding="utf-8"))


def _objects(raw):
    return next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]


def _layer(raw, name):
    return next(layer for layer in raw["layers"] if layer["name"] == name)["data"]


def _reach(m, start):
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def test_gwanghwamun_uses_variant_zero_and_stone_bench_is_a_seat():
    p = get_place("office-gwanghwamun")
    assert (p.template, p.variant) == (TEMPLATE, 0)
    assert get_place("office-euljiro").template == "alley_market"  # 을지로는 레트로 골목(T70)
    assert "bench_stone" in SEAT_DECOR
    for v in VARIANTS:
        assert template_map_path(TEMPLATE, v, SETTINGS).name == f"hanok_old_town_v{v}.json"
    # 맵 파일이 없는 알 수 없는 템플릿은 강남 맵으로 대신한다
    assert template_map_path("no_such_template", 0, SETTINGS) == SETTINGS.MAP_PATH


@pytest.mark.parametrize("variant", VARIANTS)
def test_common_rules_and_every_bench_seat_reachable_from_spawn(variant):
    m = load_tilemap(template_map_path(TEMPLATE, variant, SETTINGS))
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.prop_stands()) == 6
    assert len(m.benches) >= 4  # 돌 벤치(2칸) 2~3개
    seen = _reach(m, m.spawns[0])
    assert all(s in seen for s in m.spawns)
    # 스폰에서 모든 벤치의 앉는 칸(밑동 바로 아래)까지 걸어서 가고, 그 칸에서 앉을 수 있다
    for bx, by in m.benches:
        assert (bx, by + 1) in seen and m.can_sit_at(bx, by + 1)
        assert not m.is_walkable(bx, by)  # 벤치 밑동은 막혀 있다(위로 걸어 들어갈 수 없다)
    # 게시판·거치대 옆 칸도 닿는다(check_common_rules 가 시작 때 확인하는 것을 다시 고정)
    near = ((0, 0), (1, 0), (-1, 0), (0, 1))
    assert any((m.board[0] + dx, m.board[1] + dy) in seen for dx, dy in near)


@pytest.mark.parametrize("variant", VARIANTS)
def test_walls_and_edges_block(variant):
    """외벽 띠·담 밑 4행·좌우·아래 가장자리는 통과 불가, 5행부터 걷는다. 소품 밑동도 막힌다."""
    m = load_tilemap(template_map_path(TEMPLATE, variant, SETTINGS))
    assert all(not m.is_walkable(0, y) and not m.is_walkable(29, y) for y in range(20))
    assert all(not m.is_walkable(x, 19) for x in range(30))
    assert all(not m.is_walkable(x, y) for x in range(30) for y in range(5))
    assert m.is_walkable(13, 5) and m.is_walkable(13, 9) and m.is_walkable(1, 18)
    # 스폰에서 벽 안(외벽 띠)으로는 어떻게 해도 못 들어간다
    seen = _reach(m, m.spawns[0])
    assert not any(y < 5 for _x, y in seen)
    # 밑동 막힌 소품(해태·돌 벤치·청사초롱·화단)은 모두 통행 불가 칸이다
    for o in _objects(_raw(TEMPLATE, variant)):
        if o["type"] != "decor_image" or o["name"].startswith(FLAT):
            continue
        by = (o["y"] + o["height"]) // 16 - 1
        cols = range(o["x"] // 16, (o["x"] + o["width"]) // 16)
        blocked = [x for x in cols if not m.is_walkable(x, by)]
        assert blocked, f"{o['name']} 밑동이 막혀 있지 않음"


@pytest.mark.parametrize("variant", VARIANTS)
def test_no_road_features_so_no_bus_taxi_or_signals(variant):
    """ADR-088: 차도 오브젝트와 택시·신호등 그림이 없으면 버스·택시·신호등이 안 나온다."""
    objs = _objects(_raw(TEMPLATE, variant))
    assert not [o for o in objs if o["type"] in ("bus_lane", "crosswalk", "taxi_bay")]
    assert not [o for o in objs if o["name"] in ("taxi", "taxi_sign", "traffic_light", "bus_stop")]


@pytest.mark.parametrize("variant", VARIANTS)
def test_stage_slots_match_gangnam_and_variants_share_ground(variant):
    base, cur = _raw(DEFAULT_TEMPLATE, 0), _raw(TEMPLATE, variant)

    def slots(raw):
        objs = [o for o in _objects(raw) if o["type"] in SLOT_TYPES]
        return [{k: v for k, v in o.items() if k != "id"} for o in objs]

    assert slots(cur) == slots(base)  # 스폰·전광판·이름판 슬롯·소품 거치대·board 가 강남과 같다
    # 클라이언트는 같은 계열에서 바닥 레이어를 안 바꾸니 변형끼리 바닥이 같다
    assert _layer(cur, "ground") == _layer(_raw(TEMPLATE, 0), "ground")
    assert cur["tilesets"][0]["name"] == "hanok_tiles"


@pytest.mark.parametrize("variant", VARIANTS)
def test_place_sign_slot_hides_no_decor(variant):
    """이름판 슬롯을 가리는 장식이 없다(외벽 띠·바닥에 깔리는 그림은 제외)."""
    raw = _raw(TEMPLATE, variant)
    slot = next(o for o in _objects(raw) if o["type"] == "place_sign")
    sx0, sy0, sx1, sy1 = slot["x"], slot["y"], slot["x"] + slot["width"], slot["y"] + slot["height"]
    for o in _objects(raw):
        if o["type"] != "decor_image" or o["name"].startswith(FLAT):
            continue
        x0, y0, x1, y1 = o["x"], o["y"], o["x"] + o["width"], o["y"] + o["height"]
        apart = x1 <= sx0 or x0 >= sx1 or y1 <= sy0 or y0 >= sy1
        assert apart, f"{o['name']} 가 이름판 슬롯과 겹침"


@pytest.mark.parametrize("variant", VARIANTS)
def test_decor_files_exist(variant):
    decor = SETTINGS.MAP_PATH.parent.parent / "decor"
    names = {o["name"] for o in _objects(_raw(TEMPLATE, variant)) if o["type"] == "decor_image"}
    assert {f"hanok_wall_v{variant}", f"hanok_ground_v{variant}"} <= names
    # 밤 덧그림은 맵 오브젝트가 아니라 외벽 띠 이름으로 찾는다
    assert (decor / f"hanok_glow_v{variant}.png").exists()
    for n in names:
        assert (decor / f"{n}.png").exists(), n
    assert (SETTINGS.MAP_PATH.parent.parent / "tiles" / "hanok_tiles.png").exists()


def test_hub_loads_gwanghwamun_map_and_variants_differ():
    keys = {(p.template, p.variant) for p in all_places()}
    assert (TEMPLATE, 0) in keys
    maps = load_template_maps(keys | {(TEMPLATE, 1), (TEMPLATE, 2)}, SETTINGS)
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

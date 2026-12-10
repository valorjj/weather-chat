"""station_cross 변형 맵(R9, ADR-100): 모든 변형이 공통 맵 규칙을 지키는지."""

import json
from collections import deque

import pytest

from app.config import Settings
from app.regions import all_places, get_place
from app.room.hub import DEFAULT_TEMPLATE, load_template_maps, template_map_path
from app.room.tilemap import TilemapError, check_common_rules, load_tilemap, parse_tilemap

SETTINGS = Settings(_env_file=None)
VARIANTS = sorted({p.variant for p in all_places() if p.template == DEFAULT_TEMPLATE})
SLOT_NAME = "place_sign"


def _raw(variant):
    path = template_map_path(DEFAULT_TEMPLATE, variant, SETTINGS)
    return json.loads(path.read_text(encoding="utf-8"))


def _objects(raw):
    return next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]


def _layer(raw, name):
    return next(layer for layer in raw["layers"] if layer["name"] == name)["data"]


def test_variant_zero_is_gangnam_map_and_all_variants_used():
    assert template_map_path(DEFAULT_TEMPLATE, 0, SETTINGS) == SETTINGS.MAP_PATH
    assert VARIANTS == [0, 1, 2, 3, 4, 5]
    assert get_place("gu-gangnam").variant == 0


@pytest.mark.parametrize("variant", VARIANTS)
def test_common_rules(variant):
    path = template_map_path(DEFAULT_TEMPLATE, variant, SETTINGS)
    m = load_tilemap(path)
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.prop_stands()) == 6
    start = m.spawns[0]
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    assert all(s in seen for s in m.spawns)  # 모든 스폰이 서로 걸어서 닿는다
    assert len(m.benches) >= 12  # 긴 벤치 2개 + 정류장(+ 변형 벤치) 밑동


@pytest.mark.parametrize("variant", VARIANTS)
def test_variant_keeps_scene_objects_and_ground_identical(variant):
    """연출 오브젝트·바닥은 모든 변형이 같다(클라이언트는 decor 그림과 충돌만 바꾼다)."""
    base, cur = _raw(0), _raw(variant)
    for name in ("ground", "decor"):
        assert _layer(cur, name) == _layer(base, name)

    def scene(raw):
        keep = ("spawn", "board", "prop_stand", "billboard", "bus_lane", "crosswalk", "taxi_bay")
        keep += (SLOT_NAME,)
        os = [o for o in _objects(raw) if o["type"] in keep or o["name"] in ("taxi", "taxi_sign")]
        return [{k: v for k, v in o.items() if k != "id"} for o in os]

    assert scene(cur) == scene(base)


@pytest.mark.parametrize("variant", VARIANTS)
def test_place_sign_slot_hides_no_decor(variant):
    """이름판 슬롯(R7)에 거는 판이 외벽 밖 어떤 장식도 가리지 않는다."""
    raw = _raw(variant)
    slot = next(o for o in _objects(raw) if o["type"] == SLOT_NAME)
    sx0, sy0, sx1, sy1 = slot["x"], slot["y"], slot["x"] + slot["width"], slot["y"] + slot["height"]
    for o in _objects(raw):
        if o["type"] != "decor_image" or o["name"].startswith(("street_row", "foot_strip")):
            continue
        x0, y0, x1, y1 = o["x"], o["y"], o["x"] + o["width"], o["y"] + o["height"]
        apart = x1 <= sx0 or x0 >= sx1 or y1 <= sy0 or y0 >= sy1
        assert apart, f"{o['name']} 가 이름판 슬롯과 겹침"


@pytest.mark.parametrize("variant", VARIANTS)
def test_variant_decor_names_and_files(variant):
    raw = _raw(variant)
    suffix = "" if variant == 0 else f"_v{variant}"
    names = {o["name"] for o in _objects(raw) if o["type"] == "decor_image"}
    assert {f"street_row{suffix}", f"foot_strip{suffix}"} <= names
    decor = SETTINGS.MAP_PATH.parent.parent / "decor"
    for n in (f"street_row{suffix}", f"foot_strip{suffix}"):
        assert (decor / f"{n}.png").exists()


def test_places_load_their_variant_map():
    keys = {(p.template, p.variant) for p in all_places()}
    maps = load_template_maps(keys, SETTINGS)
    assert set(maps) >= keys
    assert maps[(DEFAULT_TEMPLATE, 1)] is not maps[(DEFAULT_TEMPLATE, 0)]
    # 소품 배치가 다르면 충돌 칸도 다르다
    assert maps[(DEFAULT_TEMPLATE, 2)].blocked != maps[(DEFAULT_TEMPLATE, 0)].blocked


def test_rule_violation_fails_check():
    raw = _raw(0)
    col = next(layer for layer in raw["layers"] if layer["name"] == "collision")
    for y in range(20):  # 세로 벽으로 스폰을 둘로 가른다
        col["data"][y * 30 + 13] = 1
        col["data"][y * 30 + 12] = 1
    with pytest.raises(TilemapError):
        check_common_rules(parse_tilemap(raw))


def test_custom_map_path_is_used_for_every_variant(tmp_path):
    p = tmp_path / "tiny.json"
    p.write_text(SETTINGS.MAP_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    s = Settings(_env_file=None, MAP_PATH=p)
    assert template_map_path(DEFAULT_TEMPLATE, 3, s) == p


@pytest.mark.parametrize("variant", VARIANTS)
def test_lower_sidewalk_only_traffic_lights_and_no_street_trees_on_top(variant):
    """ADR-119: 횡단보도 아래 보도(17행~)는 신호등만. 가로수는 ADR-132로 뺐다."""
    decor = [o for o in _objects(_raw(variant)) if o["type"] == "decor_image"]
    lower = {o["name"] for o in decor if o["y"] >= 17 * 16}
    assert lower == {"traffic_light"}
    assert not [o for o in decor if o["name"] == "street_tree"]


@pytest.mark.parametrize("variant", VARIANTS)
def test_place_sign_on_top_wall_and_old_spot_walkable(variant):
    """ADR-119: 이름판 슬롯은 위쪽 외벽 앞 가운데(전광판과 안 겹침), 옛 기둥 칸은 걸을 수 있다."""
    m = load_tilemap(template_map_path(DEFAULT_TEMPLATE, variant, SETTINGS))
    slot = next(o for o in _objects(_raw(variant)) if o["type"] == SLOT_NAME)
    assert (slot["x"], slot["y"], slot["width"], slot["height"]) == (152, 0, 176, 66)
    bb = next(o for o in _objects(_raw(variant)) if o["type"] == "billboard")
    assert slot["x"] + slot["width"] <= bb["x"]
    assert m.is_walkable(9, 8) and m.is_walkable(15, 8)
    assert all(m.is_walkable(x, 4) for x in range(9, 21))


def _decor(variant):
    return [o for o in _objects(_raw(variant)) if o["type"] == "decor_image"]


def _cells(o, with_seat=False):
    """오브젝트가 덮는 칸(x0, y0, x1, y1 포함). 벤치는 앞 칸(앉는 칸) 한 줄을 더한다."""
    x0, y0 = o["x"] // 16, o["y"] // 16
    x1, y1 = x0 + o["width"] // 16 - 1, y0 + o["height"] // 16 - 1
    return (x0, y0, x1, y1 + 1) if with_seat else (x0, y0, x1, y1)


def _gap(a, b):
    """두 칸 사각형 사이 빈 칸 수(가로·세로 중 큰 쪽). 겹치면 음수."""
    gx = max(a[0] - b[2], b[0] - a[2]) - 1
    gy = max(a[1] - b[3], b[1] - a[3]) - 1
    return max(gx, gy)


@pytest.mark.parametrize("variant", VARIANTS)
def test_no_sidewalk_trees_in_any_variant(variant):
    """ADR-132: 보도 위 화분 나무(planter_tree)·가로수(street_tree)는 모든 변형에서 없다."""
    assert not [o for o in _decor(variant) if o["name"] in ("planter_tree", "street_tree")]


@pytest.mark.parametrize("variant", VARIANTS)
def test_metal_benches_apart_from_signals_and_other_props(variant):
    """ADR-132·133: 쇠 벤치 2개(나무 없음). 신호등과 2칸·다른 소품과 1칸 이상."""
    decor = _decor(variant)
    benches = [o for o in decor if o["name"] == "bench_metal"]
    assert len(benches) == 2 and not [o for o in decor if o["name"] == "bench"]
    assert all((o["width"], o["height"]) == (64, 16) for o in benches)
    signals = [o for o in decor if o["name"] == "traffic_light"]
    assert len(signals) == 4
    for b in benches:
        bc = _cells(b, with_seat=True)
        for sg in signals:
            assert _gap(bc, _cells(sg)) >= 2, (variant, b["x"], sg["x"], sg["y"])
        for o in decor:
            if o is b or o["name"].startswith(("street_row", "foot_strip")):
                continue  # 외벽·발밑 띠는 벤치 뒤 바닥 그림
            other = _cells(o, with_seat=o["name"] == "bench_metal")
            assert _gap(bc, other) >= 1, (variant, b["x"], o["name"])


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_bench_seat_reachable_from_spawn(variant):
    """모든 벤치(쇠 벤치·정류장)의 앉는 칸이 스폰에서 걸어 닿는다."""
    m = load_tilemap(template_map_path(DEFAULT_TEMPLATE, variant, SETTINGS))
    metal_objs = [o for o in _decor(variant) if o["name"] == "bench_metal"]
    metal = {(o["x"] // 16 + i, o["y"] // 16) for o in metal_objs for i in range(4)}
    assert len(metal) == 8 and metal <= set(m.benches)
    start = m.spawns[0]
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    for bx, by in m.benches:
        assert (bx, by + 1) in seen and m.is_walkable(bx, by + 1)
        assert not m.is_walkable(bx, by)  # 밑동은 막힘

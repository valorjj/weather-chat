import json

import pytest

from app.config import Settings
from app.room.tilemap import TilemapError, load_tilemap, parse_tilemap
from tests.room.conftest import make_map


def test_load_fixture(map_path):
    m = load_tilemap(map_path)
    assert (m.width, m.height) == (5, 5)
    assert m.spawn_points() == [(0, 0), (4, 4)]
    assert m.board_tile() == (2, 2)
    assert m.prop_stands() == {"UMBRELLA": (3, 1)}
    assert not m.is_walkable(1, 1)
    assert m.is_walkable(0, 0)
    assert not m.is_walkable(-1, 0) and not m.is_walkable(5, 0) and not m.is_walkable(0, 5)


def test_real_map_loads():
    m = load_tilemap(Settings(_env_file=None).MAP_PATH)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) == 8
    assert len(m.prop_stands()) == 6
    assert all(m.is_walkable(*s) for s in m.spawn_points())


def _objs(*extra):
    return [{"id": 1, "type": "spawn", "x": 0, "y": 0}, *extra]


STAND_X = {"type": "prop_stand", "name": "X", "x": 0, "y": 16}
SP_ODD = {"type": "spawn", "x": 8, "y": 0}
SP_OUT = {"type": "spawn", "x": 160, "y": 0}
SP_WALL = {"type": "spawn", "x": 16, "y": 16}
BOARD = {"id": 9, "type": "board", "x": 32, "y": 32}


@pytest.mark.parametrize(
    "mutate, msg",
    [
        (lambda m: m.update(orientation="isometric"), "orthogonal"),
        (lambda m: m.update(tilewidth=32), "16px"),
        (lambda m: m["layers"].pop(1), "collision"),
        (lambda m: m["layers"].pop(2), "objects"),
        (lambda m: m["layers"][1].update(data=[0] * 3), "길이"),
        (lambda m: m["layers"][2].update(objects=_objs()), "board"),
        (lambda m: m["layers"][2].update(objects=[BOARD]), "spawn"),
        (lambda m: m["layers"][2].update(objects=_objs(BOARD, BOARD)), "board"),
        (lambda m: m["layers"][2].update(objects=_objs(BOARD, SP_ODD)), "배수"),
        (lambda m: m["layers"][2].update(objects=_objs(BOARD, SP_OUT)), "맵 밖"),
        (lambda m: m["layers"][2].update(objects=_objs(BOARD, SP_WALL)), "통과 불가"),
        (lambda m: m["layers"][2].update(objects=_objs(BOARD, STAND_X)), "gear_props"),
    ],
)  # fmt: skip
def test_rule_violations(mutate, msg):
    m = make_map()
    mutate(m)
    with pytest.raises(ValueError, match=msg):
        parse_tilemap(m)


def test_bad_files(tmp_path):
    with pytest.raises(TilemapError, match="읽을 수 없습니다"):
        load_tilemap(tmp_path / "nope.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{")
    with pytest.raises(TilemapError, match="JSON"):
        load_tilemap(bad)
    bad.write_text(json.dumps({"orientation": "orthogonal"}))
    with pytest.raises(TilemapError, match="bad.json"):
        load_tilemap(bad)


def test_app_start_fails_on_bad_map(make_client, tmp_path):
    bad = tmp_path / "b.json"
    bad.write_text(json.dumps(make_map(objects=[])))
    with pytest.raises(TilemapError):
        make_client(MAP_PATH=bad)


def test_real_map_tileset_spec():
    """ADR-046: 타일셋 규격과 decor_image 오브젝트 존재."""
    import json

    raw = json.loads(Settings(_env_file=None).MAP_PATH.read_text(encoding="utf-8"))
    ts = raw["tilesets"][0]
    assert (ts["name"], ts["tilecount"], ts["imagewidth"]) == ("plaza_tiles", 34, 544)
    objs = next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]
    assert any(o["type"] == "decor_image" for o in objs)


def test_real_map_reachability():
    """모든 스폰에서 board·거치대 옆 칸까지 걸어서 간다(횡단보도 경유, ADR-046)."""
    from collections import deque

    m = load_tilemap(Settings(_env_file=None).MAP_PATH)
    for spawn in m.spawn_points():
        seen, q = {spawn}, deque([spawn])
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and m.is_walkable(*n):
                    seen.add(n)
                    q.append(n)
        targets = [m.board_tile(), *m.prop_stands().values()]
        for tx, ty in targets:
            assert (tx, ty) in seen or any(
                (tx + dx, ty + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
            ), f"{spawn} 에서 {(tx, ty)} 에 갈 수 없음"
        assert m.board_tile() in seen  # 게시판 그림 없앰(ADR-055): board 오브젝트는 호환용
        assert not m.is_walkable(5, 0) and not m.is_walkable(5, 12) and m.is_walkable(14, 14)
        # 택시 베이(ADR-060): 차도 칸 x2~5·y9~11 은 못 걷고, 옆 표지판 보도(1,9)·(6,10)은 걷는다
        assert all(not m.is_walkable(x, y) for x in range(2, 6) for y in range(9, 12))
        assert m.is_walkable(1, 11) and m.is_walkable(6, 10) and m.is_walkable(3, 8)


def test_decor_image_objects_ignored():
    m = make_map()
    decor = {"type": "decor_image", "name": "bldg_a", "x": 7, "y": 5, "width": 160, "height": 48}
    m["layers"][2]["objects"] = _objs(BOARD, decor)
    assert parse_tilemap(m).board_tile() == (2, 2)


def test_client_only_scene_objects_ignored():
    """billboard·bus_lane·crosswalk·taxi_bay(ADR-088)는 클라이언트 전용:
    16의 배수가 아닌 픽셀 좌표여도 서버는 무시한다."""
    m = make_map()
    extra = [
        {
            "id": 5,
            "type": "billboard",
            "name": "billboard",
            "x": 362,
            "y": 2,
            "width": 116,
            "height": 36,
        },
        {
            "id": 6,
            "type": "bus_lane",
            "name": "bus_lane_1",
            "x": 0,
            "y": 194,
            "width": 480,
            "height": 32,
            "properties": [{"name": "dir", "type": "int", "value": -1}],
        },
        {
            "id": 7,
            "type": "crosswalk",
            "name": "crosswalk",
            "x": 7,
            "y": 5,
            "width": 64,
            "height": 80,
        },
        {
            "id": 8,
            "type": "taxi_bay",
            "name": "taxi_bay",
            "x": 33,
            "y": 145,
            "width": 64,
            "height": 48,
        },
    ]
    m["layers"][2]["objects"] = _objs(BOARD, *extra)
    t = parse_tilemap(m)
    assert t.board_tile() == (2, 2) and t.spawn_points() == [(0, 0)]


def test_real_map_has_scene_objects_and_server_unaffected():
    raw = json.loads(open(Settings(_env_file=None).MAP_PATH, encoding="utf-8").read())
    types = {
        o["type"] for layer in raw["layers"] if layer["name"] == "objects" for o in layer["objects"]
    }
    assert {"billboard", "bus_lane", "crosswalk", "taxi_bay"} <= types
    assert len(parse_tilemap(raw).spawn_points()) == 8

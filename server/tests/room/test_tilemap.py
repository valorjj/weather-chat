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


def test_real_map_collision_and_objects_unchanged_by_art_swap():
    """ADR-042: 그림만 교체했으므로 충돌·오브젝트 레이어는 교체 전과 바이트 단위로 같아야 한다."""
    import hashlib
    import json

    raw = json.loads(Settings(_env_file=None).MAP_PATH.read_text(encoding="utf-8"))
    layers = {layer["name"]: layer for layer in raw["layers"]}

    def digest(x):
        blob = json.dumps(x, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(blob).hexdigest()

    collision = "895cdb711bed5fe6da228aec9e9a46561136f13462bb096ba68999a4e836bab9"
    objects = "be2c7a0ab9d7edaca556b31755e8f8689cb654499c79f07469644e457e9babbf"
    assert digest(layers["collision"]["data"]) == collision
    assert digest(layers["objects"]["objects"]) == objects
    # 타일셋 규격: Wang 16 + 나무·표지판·그림자
    ts = raw["tilesets"][0]
    assert (ts["name"], ts["tilecount"], ts["imagewidth"]) == ("plaza_tiles", 19, 304)

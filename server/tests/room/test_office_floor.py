"""office_floor(초대 전용 사무실, T74·ADR-151·153·154) 맵.

공통 규칙, 앉는 칸 15 이상(책상 15 + 회의 테이블 4 + 소파 3), 스폰에서 모든 앉는 칸 BFS,
벽·기둥 막힘, 통창·이름판·전광판 슬롯, 초대 방이 이 맵을 쓰고 정장(여자 포함)이 입혀진다.
"""

import json
from collections import deque

from app.config import Settings
from app.room.hub import INVITE_TEMPLATE, template_map_path
from app.room.tilemap import SEAT_DECOR, check_common_rules, load_tilemap
from app.room.wardrobe import WARDROBE_ASSETS, office_suit_outfit

SETTINGS = Settings(_env_file=None)
NORTH_SEATS = (
    "office_seat",
    "office_meet",
)  # 모니터·테이블을 보고 앉는(뒷모습) decor. 클라이언트 game/sit.ts 와 같아야 한다


def _raw():
    return json.loads(template_map_path(INVITE_TEMPLATE, 0, SETTINGS).read_text(encoding="utf-8"))


def _objects(raw):
    return next(layer for layer in raw["layers"] if layer["name"] == "objects")["objects"]


def _reach(m, start):
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and m.is_walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def test_invite_template_has_its_own_map_not_the_gangnam_fallback():
    path = template_map_path(INVITE_TEMPLATE, 0, SETTINGS)
    assert path.name == "office_floor_v0.json"
    assert path != SETTINGS.MAP_PATH
    assert {"office_seat", "office_meet", "office_sofa"} <= SEAT_DECOR


def test_common_rules_and_every_seat_reachable_from_spawn():
    m = load_tilemap(template_map_path(INVITE_TEMPLATE, 0, SETTINGS))
    check_common_rules(m)
    assert (m.width, m.height) == (30, 20)
    assert len(m.spawn_points()) >= 8 and all(m.is_walkable(*s) for s in m.spawn_points())
    assert len(m.benches) >= 15  # 초대 방 정원 15명이 모두 앉을 수 있다
    seen = _reach(m, m.spawns[0])
    assert all(s in seen for s in m.spawns)
    for bx, by in m.benches:
        assert not m.is_walkable(bx, by)  # 의자(밑동) 칸은 막혀 있다
        assert (bx, by + 1) in seen and m.can_sit_at(bx, by + 1)


def test_seat_counts_and_facing_by_decor():
    """책상 15 + 회의 테이블 4 = 뒷모습(북쪽) 19칸, 소파 3칸은 정면.

    뒷모습 decor 는 3줄(48px) 높이 그림이고 맨 아랫줄(의자)이 밑동이다.
    """
    objs = [o for o in _objects(_raw()) if o["type"] == "decor_image" and o["name"] in SEAT_DECOR]
    cols = {
        n: sum(o["width"] // 16 for o in objs if o["name"] == n)
        for n in SEAT_DECOR
        if n.startswith("office")
    }
    assert cols == {"office_seat": 15, "office_meet": 4, "office_sofa": 3}
    assert sum(c for n, c in cols.items() if n in NORTH_SEATS) == 19
    for o in objs:
        assert (
            o["x"] % 16 == 0 and o["y"] % 16 == 0 and o["width"] % 16 == 0 and o["height"] % 16 == 0
        )
        if o["name"] in NORTH_SEATS:
            assert o["height"] == 48  # 모니터(윗줄) · 책상(가운데) · 의자(밑동)


def test_walls_pillars_and_stage_slots():
    m = load_tilemap(template_map_path(INVITE_TEMPLATE, 0, SETTINGS))
    assert all(not m.is_walkable(x, y) for x in range(30) for y in range(5))  # 벽+통창 5행
    assert all(not m.is_walkable(0, y) and not m.is_walkable(29, y) for y in range(20))
    assert m.is_walkable(14, 19)  # 입구 매트 줄은 걸을 수 있다
    seen = _reach(m, m.spawns[0])
    assert not any(y < 5 for _x, y in seen)
    objs = _objects(_raw())
    slots = {
        o["type"]: (o["x"], o["y"], o["width"], o["height"])
        for o in objs
        if o["type"] in ("billboard", "place_sign")
    }
    assert slots == {"billboard": (362, 2, 116, 36), "place_sign": (152, 0, 176, 66)}
    # 통창 사각형은 벽(y<80) 안: 비·눈·밤 톤이 바닥에 닿지 않는다
    windows = [o for o in objs if o["type"] == "window"]
    assert len(windows) == 1
    for w in windows:
        assert w["y"] + w["height"] <= 80 and w["x"] >= 0 and w["x"] + w["width"] <= 480
    # 가구는 벽 슬롯 영역(행 0~4)을 침범하지 않는다
    for o in objs:
        if o["type"] == "decor_image" and not o["name"].startswith(
            ("office_wall", "office_ground")
        ):
            assert o["y"] >= 80 - 16, o["name"]


def test_no_road_features():
    objs = _objects(_raw())
    assert not [o for o in objs if o["type"] in ("bus_lane", "crosswalk", "taxi_bay")]
    assert not [o for o in objs if o["name"] in ("taxi", "taxi_sign", "traffic_light", "bus_stop")]


def test_office_suit_is_navy_suit_for_both_sexes():
    """ADR-155: 여자도 top_suit(남색)를 입는다. 기존 분홍 top_blazer 는 정장으로 간주하지 않는다."""
    assert WARDROBE_ASSETS["top_suit"][1] == frozenset({"m", "f"})
    for char in ("m", "f"):
        assert office_suit_outfit(char) == {
            "hair": None,
            "top": "top_suit",
            "bottom": "bottom_slacks",
            "hat": None,
            "face": None,
            "bag": None,
        }

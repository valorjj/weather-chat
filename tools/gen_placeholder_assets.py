#!/usr/bin/env python3
"""임시 플레이스홀더 에셋 생성기 (표준 라이브러리만, 결정적 출력).

생성물 (client/public/assets/):
  (타일셋 그림 tiles/plaza_tiles.png는 tools/build_pixellab_tiles.py가 만든다, ADR-042)
  (캐릭터 시트는 ADR-035로 tools/build_character_tinytown.py가 만든다. 여기서는 만들지 않는다)
  props/(--props 옵션일 때만; 기본은 build_props_tinytown.py 결과 유지) {umbrella,muffler,gloves,light_jacket,heavy_coat,mask_tissue}.png   16x16 투명
  props/stand.png                        16x16 투명, 소품 거치대 받침 (맵 prop_stand 위치에 항상 표시)
  maps/gangnam_plaza.json                30x20 Tiled JSON (docs/02-architecture.md §4.1) = station_cross 변형 0
  maps/station_cross_v{1..5}.json        station_cross 변형 맵 (tools/map_variants.py, ADR-100)
"""
import json
import struct
import sys
import zlib
from pathlib import Path

from map_variants import STATION_CROSS_VARIANTS, suffix

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "client" / "public" / "assets"

T = (0, 0, 0, 0)  # transparent


def write_png(path, width, height, pixels):
    """pixels: height x width 의 (r,g,b,a) 2차원 리스트."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b, a in row:
            raw += bytes((r, g, b, a))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def canvas(w, h, color=T):
    return [[color for _ in range(w)] for _ in range(h)]


def rect(px, x, y, w, h, color):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if 0 <= yy < len(px) and 0 <= xx < len(px[0]):
                px[yy][xx] = color


def blit(dst, src, ox, oy):
    for y, row in enumerate(src):
        for x, c in enumerate(row):
            dst[oy + y][ox + x] = c


def rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


# ---------------------------------------------------------------- tiles
# 타일셋 plaza_tiles.png (tools/build_pixellab_tiles.py, ADR-042·046): 인덱스 0~15 = Wang 바닥 타일(코너 비트
# NW*8+NE*4+SW*2+SE, 1 = 보도블록, 0 = 차도), 16 횡단보도, 17 중앙선, 18 게시판 표지판(투명). gid = index + 1.
TILE_CROSSWALK, TILE_CENTERLINE, TILE_SIGN = 16, 17, 18
TILE_CROSSWALK_BASE = 19  # 19~33 = 횡단보도 (행 12~16) x (왼끝·가운데·오른끝), ADR-062
TILE_COUNT = 34
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가. 값은 이전 맵과 바이트 단위로 같게 유지한다.


def wang_index(nw, ne, sw, se):
    return (nw << 3) | (ne << 2) | (sw << 1) | se


# ---------------------------------------------------------------- props
def prop_umbrella():
    p = canvas(16, 16)
    c, d = rgb("#e04848"), rgb("#a02828")
    for i, w in enumerate((6, 10, 12, 14)):
        rect(p, 8 - w // 2, 2 + i, w, 1, c)
    rect(p, 1, 6, 14, 2, c)
    for x in (1, 5, 9, 13):
        rect(p, x, 7, 2, 1, d)
    rect(p, 8, 8, 1, 6, rgb("#444444"))
    rect(p, 6, 13, 3, 1, rgb("#444444"))
    return p


def prop_muffler():
    p = canvas(16, 16)
    c, d = rgb("#d4572b"), rgb("#f2c14e")
    rect(p, 2, 3, 12, 4, c)
    rect(p, 2, 5, 12, 1, d)
    rect(p, 2, 7, 4, 7, c)
    rect(p, 2, 10, 4, 1, d)
    rect(p, 2, 14, 4, 1, d)
    return p


def prop_gloves():
    p = canvas(16, 16)
    c, d = rgb("#3f9fd4"), rgb("#2a6f95")
    rect(p, 3, 6, 6, 8, c)
    for i, x in enumerate((3, 5, 7)):
        rect(p, x, 2 + (1 if i == 2 else 0), 2, 5, c)
    rect(p, 9, 8, 2, 3, c)
    rect(p, 3, 12, 6, 2, d)
    rect(p, 10, 5, 4, 8, d)
    rect(p, 11, 3, 2, 3, d)
    return p


def prop_light_jacket():
    p = canvas(16, 16)
    c, d = rgb("#6bbf6b"), rgb("#3f8a3f")
    rect(p, 4, 3, 8, 11, c)
    rect(p, 1, 4, 3, 7, c)
    rect(p, 12, 4, 3, 7, c)
    rect(p, 6, 3, 4, 2, d)
    rect(p, 7, 5, 2, 9, d)
    return p


def prop_heavy_coat():
    p = canvas(16, 16)
    c, d = rgb("#6b4a8a"), rgb("#3f2a55")
    rect(p, 3, 2, 10, 13, c)
    rect(p, 0, 3, 3, 9, c)
    rect(p, 13, 3, 3, 9, c)
    rect(p, 5, 2, 6, 3, d)
    rect(p, 7, 5, 2, 10, d)
    for y in (7, 10, 13):
        rect(p, 6, y, 1, 1, rgb("#f2c14e"))
    return p


def prop_mask():
    p = canvas(16, 16)
    w, d = rgb("#f2f2f2"), rgb("#9ab8d4")
    rect(p, 3, 5, 10, 7, w)
    for y in (6, 8, 10):
        rect(p, 3, y, 10, 1, d)
    rect(p, 1, 6, 2, 1, d)
    rect(p, 1, 10, 2, 1, d)
    rect(p, 13, 6, 2, 1, d)
    rect(p, 13, 10, 2, 1, d)
    return p


def prop_stand():
    """소품 거치대 받침: 작은 원형 받침대 (아래쪽 절반에 그려 소품이 위에 놓이게 한다)."""
    p = canvas(16, 16)
    edge, top, side = rgb("#4a3f36"), rgb("#b79b7a"), rgb("#8a7258")
    rect(p, 2, 9, 12, 1, edge)
    rect(p, 1, 10, 14, 1, edge)
    rect(p, 2, 10, 12, 1, top)
    rect(p, 1, 11, 14, 2, edge)
    rect(p, 2, 11, 12, 1, top)
    rect(p, 2, 12, 12, 1, side)
    rect(p, 2, 13, 12, 1, edge)
    rect(p, 5, 10, 6, 1, rgb("#d4bc9a"))
    return p


PROPS = {
    "umbrella": prop_umbrella,
    "muffler": prop_muffler,
    "gloves": prop_gloves,
    "light_jacket": prop_light_jacket,
    "heavy_coat": prop_heavy_coat,
    "mask_tissue": prop_mask,
}
# 맵 prop_stand 오브젝트 name (gear_props enum 값)
PROP_STANDS = ["UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE"]


def write_props():
    for name, fn in PROPS.items():
        write_png(OUT / "props" / f"{name}.png", 16, 16, fn())
    write_png(OUT / "props" / "stand.png", 16, 16, prop_stand())


# ------------------------------------------------------------------ map
W, H = 30, 20
BOARD_TILE = (14, 5)
STAND_TILES = [(4, 5), (7, 5), (10, 5), (18, 5), (21, 5), (24, 5)]
SPAWN_TILES = [(x, 18) for x in (5, 8, 11, 14, 15, 20, 23, 26)]
ROAD_ROWS = range(12, 17)  # 차도 5행(위아래 경계 칸은 절반이 보도블록). 중앙선은 14행.
CENTER_ROW = 14
CROSSWALK_COLS = range(13, 17)  # 횡단보도(통과 가능)
# 택시 베이(ADR-060): 왼쪽 위 보도를 차도로 뚫은 'ㄷ'자 승강장. (x 범위, y 범위) 칸이 차도로 판정되고 통과 불가다. 아래는 차도 12행과 이어진다.
TAXI_BAY_COLS = range(2, 6)
TAXI_BAY_ROWS = range(9, 12)
BUILDING_ROWS = 4  # 0~3행 거리 외벽(맨 위 1행은 스카이라인, ADR-054)

# 클라이언트 연출 위치 오브젝트(ADR-088, 02-architecture §4.1). 좌표·크기는 모두 픽셀이고 16의 배수일 필요 없다.
BILLBOARD_RECT = (362, 2, 116, 36)  # 전광판: 약국 지붕 위(x, y, w, h)
# 버스 차선: (이름, 그림 윗변 y, 진행 방향 -1=서쪽·1=동쪽, 속도 px/s, 다음 버스까지 ms 최소·최대, 정차 위치 = 버스 왼쪽 x 또는 None)
BUS_LANES = [
    ("bus_lane_1", 13 * 16 - 14, -1, 34, 9000, 17000, int(21.5 * 16 - 48)),  # 위 차선: 정류장(20~23열) 앞에 선다
    ("bus_lane_2", 15 * 16 - 12, 1, 30, 12000, 20000, None),
]
# 장소 이름판 슬롯(R7, ADR-094): 판은 이 사각형의 아래 가운데에 붙는다(내용이 크면 위로 자람, 최대 높이 80 = 외벽 아래 4행 윗변 y64 ~ 벤치 윗변 y144).
# 슬롯 안에 있던 장식(자전거 거치대 15,6와 10열 가로수)은 다른 빈칸으로 옮겼다 → 판이 기존 장식을 가리지 않는다. 외벽(0~3행)도 가리지 않는다.
# 통행 규칙(ADR-103): 구·시 이름판은 폭 128px 파란 표지판을 기둥 2개(9열·15열, 각 4px)에 매단 문형이다.
# 막는 칸은 기둥 밑동 2칸(8행 9열·15열)뿐이고 둘 사이(10~14열)는 판 뒤로 걸어 들어갈 수 있다(판 뒤에서는 가려진다, ADR-046). 판 크기·기둥 x는 client placeSign.ts의 SIGN_W·POST_X와 같아야 한다.
PLACE_SIGN_RECT = (7 * 16, 64, 11 * 16, 80)
PLACE_SIGN_BASE_TILES = [(9, 8), (15, 8)]
CROSSWALK_RECT = (13 * 16, 12 * 16, 4 * 16, 5 * 16)  # 횡단보도: 13~16열·12~16행
TAXI_BAY_RECT = (2 * 16, 9 * 16, 4 * 16, 3 * 16)  # 택시 베이: 2~5열·9~11행. 자리(taxi decor_image)는 따로 있다
TAXI_BAY_LANE_FRONT_Y = 12 * 16  # 정면 택시가 차선에 들어섰을 때의 윗변 y

# 여러 칸 장식 그림(decor_image 오브젝트): (이름, 왼쪽 위 칸 x, y, 가로 칸, 세로 칸, 막을 칸 = 그림 아래쪽 줄들(밑동)의 행 수)
# 오브젝트 x·y는 왼쪽 위 픽셀이며 depth는 그림 아래 가장자리 y로 정렬한다. 밑동만 충돌이고 위쪽 칸은 걸어 들어가면 그림 뒤로 가려진다.
DECOR_IMAGES = [
    ("street_row", 0, 0, 30, 4, 4),  # 스카이라인+이어진 외벽(480x64)
    ("foot_strip", 0, 4, 30, 1, 0),  # 외벽 발밑 경계석 띠(480x16, 충돌 없음·캐릭터 아래에 그림)
    ("streetlight", 2, 4, 1, 2, 1), ("streetlight", 27, 4, 1, 2, 1),
    ("planter_tree", 6, 8, 1, 2, 1), ("planter_tree", 26, 8, 1, 2, 1),
    ("planter_tree", 2, 17, 1, 2, 1), ("planter_tree", 27, 17, 1, 2, 1),
    ("bench", 8, 9, 4, 1, 1), ("bench", 14, 9, 4, 1, 1),  # 4칸 긴 벤치(4명)
    ("bus_stop", 20, 8, 4, 2, 1),  # 정류장 안 벤치도 앉을 수 있다(밑동 4칸, 앞 칸 y10은 보도)
    ("trash_bin", 26, 11, 1, 1, 1),
    # 도시 거리 소품(ADR-056): 신호등(횡단보도 모서리 4곳)·가로수·자전거 거치대·자판기·우체통
    ("traffic_light", 12, 10, 1, 2, 1), ("traffic_light", 17, 10, 1, 2, 1),
    ("traffic_light", 12, 17, 1, 2, 1), ("traffic_light", 17, 17, 1, 2, 1),
    ("street_tree", 4, 4, 2, 2, 1), ("street_tree", 20, 4, 2, 2, 1),  # 10열 가로수는 이름판 자리(R7)라 20열로 옮김
    ("street_tree", 18, 4, 2, 2, 1), ("street_tree", 23, 4, 2, 2, 1),
    ("bike_rack", 6, 17, 2, 1, 1), ("bike_rack", 21, 17, 2, 1, 1),  # 15,6 거치대는 이름판 자리(R7)라 아래 보도 6열로 옮김
    ("vending", 28, 9, 1, 2, 1), ("vending", 24, 17, 1, 2, 1),
    ("postbox", 28, 11, 1, 1, 1),
    # 택시 승강장(ADR-058): 표지 기둥 + 정면을 향한 택시 2대(밑동 줄은 통과 불가)
    ("taxi_sign", 1, 9, 1, 2, 1), ("taxi", 2, 10, 2, 2, 1), ("taxi", 4, 10, 2, 2, 1),
]


# 소품 배치 변형(ADR-100). 변형 0('base')은 위 DECOR_IMAGES 그대로. 연출 오브젝트(전광판·버스 차선·횡단보도·택시 베이·이름판 슬롯)와
# 택시 승강장·벤치 2개·정류장·신호등은 모든 배치가 같다(클라이언트가 장소를 바꿀 때 decor·충돌만 갈아 끼운다). 이름판 슬롯(7~17열·4~8행)에는 새 장식을 두지 않는다.
LAYOUTS = {
    "base": ([], []),
    # (뺄 것, 더할 것): 가로수·화분 많은 쪽
    "grove": ([], [("street_tree", 26, 6, 2, 2, 1), ("planter_tree", 9, 17, 1, 2, 1), ("planter_tree", 18, 17, 1, 2, 1)]),
    # 벤치·자판기 많은 쪽: 윗줄 가로수 2그루와 21열 자전거 거치대를 빼고 아래 보도에 벤치(앞 칸 18행에 앉는다)·자판기를 더한다.
    # 아래 보도 두 줄 중 한 줄은 늘 열려 있어야 하므로(신호등 12·17열 밑동이 18행을 막는다) 벤치는 신호등 사이(13~16열)가 아니라 19~22열에 둔다.
    "bench": ([("street_tree", 18, 4), ("street_tree", 23, 4), ("bike_rack", 21, 17)],
              [("bench", 19, 17, 4, 1, 1), ("vending", 28, 6, 1, 2, 1)]),
}


def decor_images_for(variant):
    """변형의 decor_image 목록: street_row·foot_strip 은 변형 그림 이름으로, 소품은 배치 규칙대로."""
    layout = next(v[4] for v in STATION_CROSS_VARIANTS if v[0] == variant)
    drop, add = LAYOUTS[layout]
    out = []
    for name, tx, ty, tw, th, base in DECOR_IMAGES:
        if (name, tx, ty) in drop:
            continue
        out.append((name + suffix(variant) if name in ("street_row", "foot_strip") else name, tx, ty, tw, th, base))
    return out + list(add)


def write_map(variant=0):
    def gid(idx):
        return idx + 1

    def road_cell(x, y):
        x = min(max(x, 0), W - 1)  # 맵 가장자리에서 바깥으로 그대로 이어지는 것으로 본다
        return y in ROAD_ROWS or (x in TAXI_BAY_COLS and y in TAXI_BAY_ROWS)

    # 정점(칸 모서리)은 둘러싼 4칸이 모두 차도일 때만 차도 코너다 → 차도 경계 칸(베이 가장자리 포함)은 절반이 보도블록인 경계 타일이 된다.
    def sidewalk_vertex(vx, vy):
        return not all(road_cell(cx, cy) for cx in (vx - 1, vx) for cy in (vy - 1, vy))

    ground = []
    collision = []
    decor = []
    for y in range(H):
        for x in range(W):
            g = wang_index(sidewalk_vertex(x, y), sidewalk_vertex(x + 1, y),
                           sidewalk_vertex(x, y + 1), sidewalk_vertex(x + 1, y + 1))
            c = x in (0, W - 1) or y == H - 1 or y < BUILDING_ROWS  # 맵 가장자리 + 빌딩 외벽
            if x in TAXI_BAY_COLS and y in TAXI_BAY_ROWS:
                c = True  # 택시 베이(차도): 사람은 못 걷는다
            if y in ROAD_ROWS:
                c = c or x not in CROSSWALK_COLS
                if x in CROSSWALK_COLS:  # 차도 5행 전체에 가로 막대(중앙선도 이 구간에서는 끊김)
                    kind = 0 if x == CROSSWALK_COLS[0] else 2 if x == CROSSWALK_COLS[-1] else 1
                    g = TILE_CROSSWALK_BASE + (y - ROAD_ROWS[0]) * 3 + kind
                elif y == CENTER_ROW:
                    g = TILE_CENTERLINE
            d = 0  # 게시판 표지판은 없앴다(ADR-055). board 오브젝트는 서버 호환용으로만 남긴다
            decor.append(d)
            ground.append(gid(g))
            collision.append(COLLISION_GID if c else 0)
    decor_images = decor_images_for(variant)
    for _name, tx, ty, tw, th, base in decor_images:  # 장식 그림 밑동은 통과 불가
        for yy in range(ty + th - base, ty + th):
            for xx in range(tx, tx + tw):
                collision[yy * W + xx] = COLLISION_GID

    for tx, ty in PLACE_SIGN_BASE_TILES:
        collision[ty * W + tx] = COLLISION_GID

    objects = []
    nid = 1

    def obj(name, typ, tx, ty):
        nonlocal nid
        o = {"id": nid, "name": name, "type": typ, "x": tx * 16, "y": ty * 16,
             "width": 16, "height": 16, "rotation": 0, "visible": True}
        nid += 1
        return o

    for i, (tx, ty) in enumerate(SPAWN_TILES):
        objects.append(obj(f"spawn_{i + 1}", "spawn", tx, ty))
    objects.append(obj("board", "board", *BOARD_TILE))
    for name, (tx, ty) in zip(PROP_STANDS, STAND_TILES):
        objects.append(obj(name, "prop_stand", tx, ty))
    for name, tx, ty, tw, th, _base in decor_images:
        o = obj(name, "decor_image", tx, ty)
        o["width"], o["height"] = tw * 16, th * 16
        objects.append(o)

    def pobj(name, typ, x, y, w, h, props=None):
        nonlocal nid
        o = {"id": nid, "name": name, "type": typ, "x": x, "y": y,
             "width": w, "height": h, "rotation": 0, "visible": True}
        if props:
            o["properties"] = [
                {"name": k, "type": "float" if isinstance(v, float) else "int", "value": v}
                for k, v in props.items()
            ]
        nid += 1
        return o

    objects.append(pobj("billboard", "billboard", *BILLBOARD_RECT))
    for name, ly, ldir, speed, gap_min, gap_max, stop_x in BUS_LANES:
        props = {"dir": ldir, "speed": speed, "gap_min": gap_min, "gap_max": gap_max}
        if stop_x is not None:
            props["stop_x"] = stop_x
        objects.append(pobj(name, "bus_lane", 0, ly, W * 16, 32, props))
    objects.append(pobj("crosswalk", "crosswalk", *CROSSWALK_RECT))
    objects.append(pobj("taxi_bay", "taxi_bay", *TAXI_BAY_RECT, {"lane_front_y": TAXI_BAY_LANE_FRONT_Y}))
    objects.append(pobj("place_sign", "place_sign", *PLACE_SIGN_RECT))

    m = {
        "compressionlevel": -1,
        "height": H,
        "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": W, "height": H,
             "x": 0, "y": 0, "opacity": 1, "visible": True, "data": ground},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": W, "height": H,
             "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown",
             "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": W, "height": H,
             "x": 0, "y": 0, "opacity": 1, "visible": True, "data": decor},
        ],
        "nextlayerid": 5,
        "nextobjectid": nid,
        "orientation": "orthogonal",
        "renderorder": "right-down",
        "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [
            {"columns": TILE_COUNT, "firstgid": 1, "image": "../tiles/plaza_tiles.png",
             "imageheight": 16, "imagewidth": 16 * TILE_COUNT, "margin": 0, "name": "plaza_tiles",
             "spacing": 0, "tilecount": TILE_COUNT, "tileheight": 16, "tilewidth": 16}
        ],
        "tilewidth": 16,
        "type": "map",
        "version": "1.10",
        "width": W,
    }
    p = OUT / "maps" / ("gangnam_plaza.json" if variant == 0 else f"station_cross_v{variant}.json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    # 타일셋 그림은 tools/build_pixellab_tiles.py가 만든다(ADR-042). 여기서는 맵 JSON만 만든다.
    # 소품·받침은 Tiny Town 화풍 자체 제작 도트(tools/build_props_tinytown.py)로 대체했다. 옛 플레이스홀더가 필요할 때만 --props.
    if "--props" in sys.argv:
        write_props()
    for v, *_ in STATION_CROSS_VARIANTS:
        write_map(v)
    (OUT / "ui").mkdir(parents=True, exist_ok=True)
    print(f"placeholder assets written to {OUT}")


if __name__ == "__main__":
    main()

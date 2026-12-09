#!/usr/bin/env python3
"""임시 플레이스홀더 에셋 생성기 (표준 라이브러리만, 결정적 출력).

생성물 (client/public/assets/):
  (타일셋 그림 tiles/plaza_tiles.png는 tools/build_pixellab_tiles.py가 만든다, ADR-042)
  (캐릭터 시트는 ADR-035로 tools/build_character_tinytown.py가 만든다. 여기서는 만들지 않는다)
  props/(--props 옵션일 때만; 기본은 build_props_tinytown.py 결과 유지) {umbrella,muffler,gloves,light_jacket,heavy_coat,mask_tissue}.png   16x16 투명
  props/stand.png                        16x16 투명, 소품 거치대 받침 (맵 prop_stand 위치에 항상 표시)
  maps/gangnam_plaza.json                30x20 Tiled JSON (docs/02-architecture.md §4.1)
"""
import json
import struct
import sys
import zlib
from pathlib import Path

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
# 타일셋 plaza_tiles.png (tools/build_pixellab_tiles.py, ADR-042): 인덱스 0~15 = Wang 바닥 타일(코너 비트
# NW*8+NE*4+SW*2+SE, 1 = 보도블록), 16 나무(투명), 17 표지판(투명), 18 나무 그림자(반투명). gid = index + 1.
TILE_WANG0 = 0
TILE_TREE, TILE_SIGN, TILE_SHADOW = 16, 17, 18
TILE_COUNT = 19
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
BOARD_TILE = (14, 2)
STAND_TILES = [(4, 2), (7, 2), (10, 2), (18, 2), (21, 2), (24, 2)]
SPAWN_TILES = [(x, 17) for x in (5, 8, 11, 14, 17, 20, 23, 26)]
FLOWERBEDS = [(10, 8), (19, 8), (10, 12), (19, 12), (14, 10), (15, 10)]


def write_map():
    def gid(idx):
        return idx + 1

    # 보도블록 영역 = 옛 맵의 포장석 칸(x 6~23, y 4~15). 정점(칸 모서리)은 둘러싼 4칸이 모두 포장석이면 보도블록 코너다.
    def paved_cell(x, y):
        return 6 <= x <= 23 and 4 <= y <= 15

    def paved_vertex(vx, vy):
        return all(paved_cell(vx + dx, vy + dy) for dx in (-1, 0) for dy in (-1, 0))

    trees = set(FLOWERBEDS)
    ground = []
    collision = []
    decor = []
    for y in range(H):
        for x in range(W):
            forest = x in (0, W - 1) or y in (0, H - 1)  # 외곽 숲: 잔디 바닥 + decor 나무
            c = forest
            g = wang_index(paved_vertex(x, y), paved_vertex(x + 1, y), paved_vertex(x, y + 1), paved_vertex(x + 1, y + 1))
            d = 0
            if forest or (x, y) in trees:
                d, c = gid(TILE_TREE), True
            elif (x, y - 1) in trees:  # 나무 바로 아래 칸에 그림자 한 줄(반투명 타일)
                d = gid(TILE_SHADOW)
            if (x, y) == BOARD_TILE:  # 현황판 표지판은 잔디 위
                d, c = gid(TILE_SIGN), True
            decor.append(d)
            ground.append(gid(g))
            collision.append(COLLISION_GID if c else 0)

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
    p = OUT / "maps" / "gangnam_plaza.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    # 타일셋 그림은 tools/build_pixellab_tiles.py가 만든다(ADR-042). 여기서는 맵 JSON만 만든다.
    # 소품·받침은 Tiny Town 화풍 자체 제작 도트(tools/build_props_tinytown.py)로 대체했다. 옛 플레이스홀더가 필요할 때만 --props.
    if "--props" in sys.argv:
        write_props()
    write_map()
    (OUT / "ui").mkdir(parents=True, exist_ok=True)
    print(f"placeholder assets written to {OUT}")


if __name__ == "__main__":
    main()

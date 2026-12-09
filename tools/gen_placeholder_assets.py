#!/usr/bin/env python3
"""임시 플레이스홀더 에셋 생성기 (표준 라이브러리만, 결정적 출력).

생성물 (client/public/assets/):
  tiles/placeholder_tiles.png            (--tiles 옵션일 때만) 16x16 타일 5개 가로 배열 (80x16). 기본은 CC0 대체본 유지(ADR-032)
  characters/placeholder_character.png   16x32 프레임, 4행(하·좌·우·상) x 3열 = 48x128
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
# 타일셋 인덱스(0 기반) → gid = index + 1
TILE_FLOOR, TILE_SIDEWALK, TILE_WALL, TILE_FLOWERBED, TILE_BOARD = range(5)
TILE_SHADOW = 5  # CC0 타일셋(build_cc0_tiles.py)에만 있는 6번째 칸


def make_tiles():
    tiles = []
    t = canvas(16, 16, rgb("#c9c2b0"))
    for i in (3, 11):
        for j in (4, 12):
            t[j][i] = rgb("#b8b19e")
    tiles.append(t)
    t = canvas(16, 16, rgb("#9aa0a6"))
    rect(t, 0, 7, 16, 1, rgb("#7d838a"))
    rect(t, 7, 0, 1, 8, rgb("#7d838a"))
    rect(t, 3, 8, 1, 8, rgb("#7d838a"))
    rect(t, 11, 8, 1, 8, rgb("#7d838a"))
    tiles.append(t)
    t = canvas(16, 16, rgb("#5c4f4a"))
    rect(t, 0, 0, 16, 2, rgb("#7a6a63"))
    rect(t, 0, 8, 16, 1, rgb("#3f3532"))
    rect(t, 8, 0, 1, 8, rgb("#3f3532"))
    rect(t, 4, 9, 1, 7, rgb("#3f3532"))
    tiles.append(t)
    t = canvas(16, 16, rgb("#c9c2b0"))
    rect(t, 1, 3, 14, 11, rgb("#6b4a2f"))
    rect(t, 2, 4, 12, 9, rgb("#3f8a3c"))
    for x, y, c in ((4, 6, "#e85d75"), (8, 8, "#f2c14e"), (11, 6, "#e85d75"), (6, 10, "#f2c14e")):
        rect(t, x, y, 2, 2, rgb(c))
    tiles.append(t)
    t = canvas(16, 16, rgb("#c9c2b0"))
    rect(t, 1, 1, 14, 11, rgb("#8a5a2b"))
    rect(t, 2, 2, 12, 9, rgb("#f1e6c8"))
    rect(t, 4, 4, 4, 3, rgb("#7fb3e8"))
    rect(t, 9, 4, 3, 2, rgb("#e8a07f"))
    rect(t, 4, 8, 7, 1, rgb("#888888"))
    rect(t, 7, 12, 2, 4, rgb("#6b4a1f"))
    tiles.append(t)
    return tiles


def write_tiles():
    tiles = make_tiles()
    px = canvas(16 * len(tiles), 16)
    for i, t in enumerate(tiles):
        blit(px, t, i * 16, 0)
    write_png(OUT / "tiles" / "placeholder_tiles.png", 16 * len(tiles), 16, px)
    return len(tiles)


# ------------------------------------------------------------ character
OUTLINE = rgb("#2b2b3a")
SKIN = rgb("#f2c9a0")
HAIR = rgb("#4a3020")
SHIRT = rgb("#4a7fd4")
PANTS = rgb("#34406b")
SHOE = rgb("#222222")


def character_frame(direction, frame):
    """16x32 프레임. frame 0=대기, 1/2=걷기."""
    f = canvas(16, 32)
    rect(f, 4, 6, 8, 9, OUTLINE)
    rect(f, 5, 7, 6, 7, SKIN)
    if direction == "up":
        rect(f, 5, 7, 6, 7, HAIR)
    else:
        rect(f, 5, 7, 6, 2, HAIR)
        eyes = {"down": (6, 9), "left": (5, 8), "right": (7, 10)}[direction]
        for ex in eyes:
            rect(f, ex, 10, 1, 2, OUTLINE)
    rect(f, 4, 15, 8, 9, OUTLINE)
    rect(f, 5, 16, 6, 7, SHIRT)
    swing = {0: 0, 1: -1, 2: 1}[frame]
    if direction in ("down", "up"):
        rect(f, 3, 16 + swing, 2, 6, SKIN)
        rect(f, 11, 16 - swing, 2, 6, SKIN)
    else:
        rect(f, 7, 16 + swing, 2, 6, SKIN)
    if frame == 0:
        rect(f, 5, 24, 3, 6, PANTS)
        rect(f, 8, 24, 3, 6, PANTS)
        rect(f, 5, 30, 3, 1, SHOE)
        rect(f, 8, 30, 3, 1, SHOE)
    else:
        a, b = (5, 8) if frame == 1 else (8, 5)
        rect(f, a, 24, 3, 5, PANTS)
        rect(f, b, 24, 3, 6, PANTS)
        rect(f, a, 29, 3, 1, SHOE)
        rect(f, b, 30, 3, 1, SHOE)
    return f


def write_character():
    dirs = ["down", "left", "right", "up"]
    px = canvas(48, 128)
    for r, d in enumerate(dirs):
        for c in range(3):
            blit(px, character_frame(d, c), c * 16, r * 32)
    write_png(OUT / "characters" / "placeholder_character.png", 48, 128, px)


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

    ground = []
    collision = []
    decor = []
    for y in range(H):
        for x in range(W):
            if x in (0, W - 1) or y in (0, H - 1):
                g, c = TILE_WALL, True
            elif 6 <= x <= 23 and 4 <= y <= 15:
                g, c = TILE_FLOOR, False
            else:
                g, c = TILE_SIDEWALK, False
            d = 0
            if (x, y) in FLOWERBEDS:  # 바닥은 그대로 두고 투명 나무를 decor 레이어에 겹친다(ADR-032)
                d, c = gid(TILE_FLOWERBED), True
            elif (x, y - 1) in FLOWERBEDS:  # 나무 바로 아래 칸에 그림자 한 줄(반투명 타일)
                d = gid(TILE_SHADOW)
            if (x, y) == BOARD_TILE:  # 현황판 표지판은 잔디 위
                g, d, c = TILE_SIDEWALK, gid(TILE_BOARD), True
            decor.append(d)
            ground.append(gid(g))
            collision.append(gid(TILE_WALL) if c else 0)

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
            {"columns": 6, "firstgid": 1, "image": "../tiles/placeholder_tiles.png",
             "imageheight": 16, "imagewidth": 96, "margin": 0, "name": "placeholder_tiles",
             "spacing": 0, "tilecount": 6, "tileheight": 16, "tilewidth": 16}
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
    # 타일은 ADR-032로 CC0 에셋(tools/build_cc0_tiles.py)이 대체했다. 옛 플레이스홀더 타일이 필요할 때만 --tiles.
    if "--tiles" in sys.argv:
        write_tiles()
    write_character()
    # 소품·받침은 Tiny Town 화풍 자체 제작 도트(tools/build_props_tinytown.py)로 대체했다. 옛 플레이스홀더가 필요할 때만 --props.
    if "--props" in sys.argv:
        write_props()
    write_map()
    (OUT / "ui").mkdir(parents=True, exist_ok=True)
    print(f"placeholder assets written to {OUT}")


if __name__ == "__main__":
    main()

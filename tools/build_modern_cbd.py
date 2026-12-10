#!/usr/bin/env python3
"""T69: modern_cbd(세련된 도심 오피스 지구) 템플릿 정식 조립 (ADR-144, docs/12-business-districts.md P1). 표준 라이브러리만, 결정적(재실행 바이트 동일).

T66 후보(tools/third_party/pixellab_modern_cbd/candidates/ 의 PixelLab 원본 3장 + build_modern_cbd_candidates.py 의 코드 그림)를 가져와
게임 에셋 규칙(docs/06-assets-2d.md)대로 client/public/assets/ 에 쓴다. PixelLab 호출 없음(후보 원본 raw_*_try1 재사용).

후보와 달라진 점(본 제작):
  - 이름판·전광판 임시 영문 글자를 뺐다(이름판은 클라이언트 placeSign.ts 가 실제 갈무리 글자로 건다).
  - A 판교형: PixelLab 캠퍼스 건물을 이름판 뒤에서 빼고 양옆(왼쪽 원본, 오른쪽 좌우 반전)으로 나눠 놓아 이름판이 건물을 가리지 않게 했다. 가운데는 낮은 유리 사옥.
  - 모든 바닥은 화강석 타일 하나(변형끼리 같음). 데크(A)·차도(B)·파란 띠(C)는 바닥에 깔리는 그림 cbd_ground_v{n} 으로 얹는다(외벽 아랫 16px 포함).
  - 외벽은 이름판(깊이 66.5)보다 뒤에 오도록 480x64(깊이 64)로 자르고, 아래 16행은 바닥 그림에 넣는다(station_cross street_row·foot_strip 과 같은 구조).
  - B 위쪽 차도(5~6행)는 통행 불가 + bus_lane 오브젝트(서쪽 진행 1차선, 버스·택시)로 traffic.ts 에 연결한다. 이 맵은 스폰·게시판·거치대 줄이 차도 아래(7행)다.
  - 밤 창문 '야근' 불빛용 창문 칸 표를 client/src/game/cbdWindows.ts 로 쓴다(buildingLights 가 읽음).

출력:
  tiles/cbd_tiles.png                          화강석 바닥 타일(가로 16*N)
  decor/cbd_wall_v{0..2}.png                   480x64 외벽(하늘·유리 건물, 불투명)
  decor/cbd_ground_v{0..2}.png                 480x256(y 64~320) 바닥에 깔리는 그림(외벽 아랫줄·데크/차도/띠)
  decor/cbd_{planter_88,planter_40,planter_80,planter_128,tree_a,tree_b,sculpture,cube,kiosk,bikes}.png   소품
  maps/modern_cbd_v{0..2}.json                 30x20 Tiled 맵
  ../../src/game/cbdWindows.ts                 외벽 창문 칸 표(자동 생성)
실행: python3 tools/build_modern_cbd.py [--preview]   (--preview: 확인용 목업 2배본을 후보 폴더 _final_{day,night}_v{n}.png 에도 쓴다)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_modern_cbd_candidates as K  # noqa: E402
from build_riverside_park_candidates import OUTLINE, T, Img, hsh, leafy_tree  # noqa: E402
from map_variants import MODERN_CBD_VARIANTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
WINDOWS_TS = ROOT / "client" / "src" / "game" / "cbdWindows.ts"
CAND = K.OUT
W, H = 30, 20
GROUND = 80
WALL_H = 64
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(station_cross 맵과 같은 값)
SPAWN_TILES = [(5, 18), (8, 18), (11, 18), (14, 18), (15, 18), (20, 18), (23, 18), (26, 18)]  # 강남 맵과 같다
STAND_X = [("UMBRELLA", 4), ("MUFFLER", 7), ("GLOVES", 10), ("LIGHT_JACKET", 18), ("HEAVY_COAT", 21), ("MASK_OR_TISSUE", 24)]
BILLBOARD_RECT = (362, 2, 116, 36)
PLACE_SIGN_RECT = (152, 0, 176, 66)
ROAD_ROWS = (5, 6)  # B 위쪽 차도 y 80~112
GRANITE = [(190, 188, 184), (184, 182, 178), (196, 194, 190)]


def hflip(im):
    out = Img(im.w, im.h)
    out.p = [row[::-1] for row in im.p]
    return out


def pad_canvas(im, cw, ch):
    """16 배수 캔버스에 아래·가운데 맞춤(밑동이 마지막 타일 행에 오도록)."""
    out = Img(cw, ch)
    out.blit(im, (cw - im.w) // 2, ch - im.h)
    return out


# ---------------------------------------------------------------- 바닥 타일(화강석)
def granite_tile(color, half, nv):
    """16x16 화강석: 후보 K.granite 와 같은 규칙(슬랩 32x16, 줄마다 반 칸 어긋남, 이음선 위 밝게·아래 어둡게)을 타일 하나에 담았다.
    half 0 = 슬랩 왼쪽 반(왼쪽 이음선 밝음), 1 = 오른쪽 반(오른쪽 이음선 어두움). nv 는 알갱이 무늬 변형."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            c = GRANITE[color]
            h = hsh(x, y, 3 + nv * 5) % 53
            if h == 0:
                c = (150, 148, 146)
            elif h in (1, 2):
                c = (208, 206, 202)
            if y == 15 or (half == 1 and x == 15):
                c = (158, 156, 154)
            elif y == 0 or (half == 0 and x == 0):
                c = (206, 204, 200)
            im.put(x, y, c + (255,))
    return im


def granite_key(c, r):
    shift = 16 if r % 2 else 0
    xo = c * 16 + shift
    return (hsh(xo // 32, r) % 3, (xo // 16) % 2, hsh(c, r, 5) % 3)


def ground_cells():
    return [[granite_key(c, r) for c in range(W)] for r in range(H)]


def tileset(cells):
    used = sorted({k for row in cells for k in row})
    sheet = Img(16 * len(used), 16)
    for i, k in enumerate(used):
        sheet.blit(granite_tile(*k), i * 16, 0)
    return used, sheet


# ---------------------------------------------------------------- 외벽
def to_rects(wins):
    """후보의 (x, y, w, h) 창 목록 → (x0, y0, x1, y1) 양끝 포함. 외벽(0~63행) 밖으로 걸치는 창은 뺀다(불빛 덧그림이 외벽 그림 위에만 얹힌다)."""
    out = []
    for (x, y, w, h) in wins:
        x0, y0, x1, y1 = x, y, x + w - 1, y + h - 1
        if x0 < 0 or x1 >= 480 or y0 < 0 or y1 >= WALL_H:
            continue
        out.append((x0, y0, x1, y1))
    return sorted(set(out), key=lambda r: (r[1], r[0]))


def facade_a():
    """A 판교형: 가운데 낮은 유리 사옥(이름판 뒤) + 양옆 PixelLab 캠퍼스(왼쪽 원본·오른쪽 좌우 반전)."""
    im = K.sky(False)
    K.far_haze(im, False, 31, 18, 34)
    wins = []
    pl = K.raw("facade_a_l")
    cw, ch = 161, 80
    left = pl.crop(18, 0, cw, ch)  # 왼쪽 날개 + 낮은 연결 + 중앙동 + 낮은 날개(오른쪽 큰 날개는 이름판 뒤라 자른다)
    right = hflip(left)
    mid = K.low_glass(180, 36, "teal")
    my = K.GROUND - 2 - 36
    im.blit(mid, 150, my)
    wins += [(150 + 2 + i * 9, my + 3 + j * 12, 7, 6) for i in range(19) for j in range(2)]
    K.shrubs(im, K.GROUND - 3, 160, 320, 12)
    im.blit(left, 0, 0)
    wins += [(gx, gy, w, h) for (gx, gy, w, h) in K.find_windows(left, 6, 5, 0.85, 20)]
    im.blit(right, 480 - cw, 0)
    wins += [(480 - cw + gx, gy, w, h) for (gx, gy, w, h) in K.find_windows(right, 6, 5, 0.85, 20)]
    im.rect(0, K.GROUND - 2, 480, 2, (96, 98, 104, 255))
    im.rect(0, K.GROUND - 2, 480, 1, (188, 190, 194, 255))
    return im, wins


FACADES = {"a": facade_a, "b": lambda: K.facade_b(False)[:2], "c": lambda: K.facade_c(False)[:2]}


# ---------------------------------------------------------------- 바닥에 깔리는 그림
def ground_overlay(kind, fac):
    """480x256(y 64~320): 외벽 아랫 16행 + 안별 바닥(A 데크 / B 차도·띠 / C 파란 띠)."""
    g = Img(480, 320)
    g.blit(fac.crop(0, WALL_H, 480, GROUND - WALL_H), 0, WALL_H)
    if kind == "a":
        K.deck(g, 48, 128, 432, 272)
        g.rect(48, 272, 384, 2, (120, 120, 118, 255))
    elif kind == "b":
        K.asphalt(g, GROUND, 112)
        K.accent_stripe(g, 224, (190, 192, 196, 255))
    else:
        K.accent_stripe(g, 128, (70, 132, 200, 255))
        K.accent_stripe(g, 256, (70, 132, 200, 255))
    return g.crop(0, WALL_H, 480, H * 16 - WALL_H)


# ---------------------------------------------------------------- 소품
def prop_images():
    return {
        "cbd_planter_88": K.planter(88, 32, 0),
        "cbd_planter_40": K.planter(40, 64, 2),
        "cbd_planter_80": K.planter(80, 32, 1),
        "cbd_planter_128": K.planter(128, 32, 0),
        "cbd_tree_a": pad_canvas(leafy_tree(0), 48, 64),
        "cbd_tree_b": pad_canvas(leafy_tree(1), 48, 64),
        "cbd_sculpture": pad_canvas(K.raw("prop_sculpture"), 64, 64),
        "cbd_cube": pad_canvas(K.cube_art(), 32, 48),
        "cbd_kiosk": pad_canvas(K.kiosk(), 32, 48),
        "cbd_bikes": pad_canvas(K.public_bikes(), 48, 32),
    }


# ---------------------------------------------------------------- 안별 소품 배치(이름, x, y 픽셀). 크기는 PNG 크기, 밑동 칸은 foot() 규칙
LAYOUTS = {
    "a": [
        ("cbd_tree_a", 16, 54), ("cbd_tree_b", 416, 54),
        ("cbd_planter_88", 8, 96), ("cbd_planter_88", 384, 96), ("cbd_planter_40", 8, 192), ("cbd_planter_40", 432, 192),
        ("cbd_sculpture", 88, 144), ("cbd_kiosk", 352, 128), ("cbd_bikes", 384, 144),
        ("bench_metal", 128, 224), ("bench_metal", 256, 224), ("bench_metal", 352, 208), ("trash_bin", 336, 240),
        ("streetlight", 144, 96), ("streetlight", 336, 96), ("streetlight", 32, 272), ("streetlight", 432, 272),
    ],
    "b": [
        ("street_tree", 72, 120), ("street_tree", 376, 120),
        ("cbd_planter_80", 48, 144), ("cbd_planter_80", 352, 144),
        ("cbd_sculpture", 208, 144), ("cbd_kiosk", 32, 224), ("cbd_bikes", 400, 224),
        ("bench_metal", 112, 224), ("bench_metal", 288, 224), ("trash_bin", 336, 256),
        ("streetlight", 16, 112), ("streetlight", 448, 112), ("streetlight", 192, 272), ("streetlight", 272, 272),
    ],
    "c": [
        ("street_tree", 416, 96), ("street_tree", 16, 160),
        ("cbd_planter_128", 96, 96), ("cbd_planter_128", 256, 96), ("bus_stop", 16, 96),
        ("cbd_cube", 224, 144), ("cbd_bikes", 384, 160), ("cbd_kiosk", 432, 224),
        ("bench_metal", 96, 224), ("bench_metal", 304, 224), ("trash_bin", 192, 256),
        ("streetlight", 160, 112), ("streetlight", 320, 112), ("streetlight", 32, 272), ("streetlight", 432, 272),
    ],
}
KNOWN_SIZES = {"bench_metal": (64, 16), "trash_bin": (16, 16), "street_tree": (32, 32), "streetlight": (16, 32), "bus_stop": (64, 32)}  # 게임 공용 decor 그림 크기


def size_of(name, props):
    return (props[name].w, props[name].h) if name in props else KNOWN_SIZES[name]


def foot(name, x, y, w, h):
    """소품이 막는 칸(x, y 칸 좌표) 집합. 화단은 차지하는 칸 전체, 큰 조형물은 아래 두 줄 가운데 두 칸, 나머지는 밑동 줄."""
    c0, c1 = x // 16, (x + w - 1) // 16
    base = (y + h - 1) // 16
    if name.startswith("cbd_planter"):
        return {(c, r) for c in range(c0, c1 + 1) for r in range(y // 16, base + 1)}
    if name == "cbd_sculpture":
        return {(c, r) for c in (c0 + 1, c0 + 2) for r in (base - 1, base)}
    if name in ("cbd_tree_a", "cbd_tree_b"):
        return set()  # 화단 위에 서 있어 화단이 막는다
    if name == "streetlight":
        return {(c0, base)}
    if name in ("cbd_kiosk", "cbd_cube"):
        return {(c, base) for c in (c0 + 0, c0 + 1)}
    return {(c, base) for c in range(c0, c1 + 1)}


def stand_row(variant):
    return 7 if variant == "b" else 5  # B 는 위쪽 차도(5~6행) 아래에 선다


def collision_cells(variant, items):
    blocked = {(x, y) for x in range(W) for y in range(H) if x in (0, W - 1) or y == H - 1 or y < GROUND // 16}
    if variant == "b":
        blocked |= {(x, y) for x in range(W) for y in ROAD_ROWS}
    for name, _x, _y, _w, _h in items:
        blocked |= foot(name, _x, _y, _w, _h)
    return blocked


def check_layout(variant, blocked):
    """스폰·게시판·거치대가 막히지 않고 서로 걸어 닿는지(서버 시작 규칙, tilemap.check_common_rules 와 같은 확인)."""
    sr = stand_row(variant)
    spots = SPAWN_TILES + [(14, sr)] + [(tx, sr) for _n, tx in STAND_X]
    for s in spots:
        assert s not in blocked, f"{variant}: {s} 가 막힘"
    seen, stack = {SPAWN_TILES[0]}, [SPAWN_TILES[0]]
    while stack:
        x, y = stack.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and 0 <= n[0] < W and 0 <= n[1] < H and n not in blocked:
                seen.add(n)
                stack.append(n)
    for s in spots:
        assert s in seen, f"{variant}: {s} 에 걸어 닿지 못함"


def build_map(variant, used, cells, props):
    index = {k: i + 1 for i, k in enumerate(used)}
    ground = [index[cells[r][c]] for r in range(H) for c in range(W)]
    items = [(n, x, y, *size_of(n, props)) for n, x, y in LAYOUTS[variant]]
    blocked = collision_cells(variant, items)
    check_layout(variant, blocked)
    collision = [COLLISION_GID if (x, y) in blocked else 0 for y in range(H) for x in range(W)]
    n = "abc".index(variant)
    objects, nid = [], 1

    def add(name, typ, x, y, w=16, h=16, properties=None):
        nonlocal nid
        o = {"id": nid, "name": name, "type": typ, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True}
        if properties:
            o["properties"] = [{"name": k, "type": "int", "value": v} for k, v in properties.items()]
        objects.append(o)
        nid += 1

    sr = stand_row(variant)
    for i, (tx, ty) in enumerate(SPAWN_TILES):
        add(f"spawn_{i + 1}", "spawn", tx * 16, ty * 16)
    add("board", "board", 14 * 16, sr * 16)
    for name, tx in STAND_X:
        add(name, "prop_stand", tx * 16, sr * 16)
    add(f"cbd_wall_v{n}", "decor_image", 0, 0, 480, WALL_H)
    add(f"cbd_ground_v{n}", "decor_image", 0, WALL_H, 480, H * 16 - WALL_H)
    for name, x, y, w, h in items:
        add(name, "decor_image", x, y, w, h)
    add("billboard", "billboard", *BILLBOARD_RECT)
    add("place_sign", "place_sign", *PLACE_SIGN_RECT)
    if variant == "b":  # 위쪽 차도: 서쪽 진행 1차선(버스 사이 3번째마다 택시). 횡단보도·택시 베이·신호등 없음 → 차가 신호 없이 흐른다
        add("bus_lane_1", "bus_lane", 0, ROAD_ROWS[0] * 16, 480, 32,
            {"dir": -1, "speed": 34, "gap_min": 6000, "gap_max": 12000, "taxi_every": 3})
    return {
        "compressionlevel": -1, "height": H, "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": ground},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [0] * (W * H)},
        ],
        "nextlayerid": 5, "nextobjectid": nid, "orientation": "orthogonal", "renderorder": "right-down", "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [{"columns": len(used), "firstgid": 1, "image": "../tiles/cbd_tiles.png", "imageheight": 16, "imagewidth": 16 * len(used), "margin": 0,
                      "name": "cbd_tiles", "spacing": 0, "tilecount": len(used), "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": W,
    }


def windows_ts(tables):
    out = ["// 자동 생성: tools/build_modern_cbd.py (T69). 직접 고치지 않는다.",
           "// modern_cbd 외벽(decor/cbd_wall_v{n}.png, 480x64) 창문 칸 [x0,y0,x1,y1](양끝 포함). buildingLights 가 밤 창문 '야근' 불빛에 쓴다.",
           "export const CBD_WINDOWS: readonly (readonly (readonly [number, number, number, number])[])[] = ["]
    for t in tables:
        out.append("  [")
        for i in range(0, len(t), 6):
            out.append("    " + " ".join(f"[{a},{b},{c},{d}]," for a, b, c, d in t[i:i + 6]))
        out.append("  ],")
    out.append("];")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- 확인용 목업(게임 렌더 순서: 바닥 → 바닥 그림 → 그림 아래 y 순) + 밤
def mock(variant, wall, ground, sheet, used, cells, props, rects, night):
    index = {k: i for i, k in enumerate(used)}
    scene = Img(480, 320, (0, 0, 0, 255))
    for r in range(H):
        for c in range(W):
            scene.blit(sheet.crop(index[cells[r][c]] * 16, 0, 16, 16), c * 16, r * 16)
    scene.blit(ground, 0, WALL_H)
    scene.blit(wall, 0, 0)
    draw = []
    for name, x, y in LAYOUTS[variant]:
        img = props.get(name) or Img.load(ASSETS / "decor" / f"{name}.png")
        draw.append((y + img.h, len(draw), img, x, y))
    for _d, _i, img, x, y in sorted(draw, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    if variant == "b":
        scene.blit(K.load_city("taxi_side"), 160, 80)
        scene.blit(K.load_city("bus_red2"), 280, 64)
    if night:
        scene = K.night_tint(scene)
        K.light_windows(scene, [(a, b, c - a + 1, d - b + 1) for a, b, c, d in rects], 0.68, 7)
    return scene


def main():
    preview = "--preview" in sys.argv
    for sub in ("decor", "maps", "tiles"):
        (ASSETS / sub).mkdir(parents=True, exist_ok=True)
    cells = ground_cells()
    used, sheet = tileset(cells)
    sheet.save(ASSETS / "tiles" / "cbd_tiles.png")
    props = prop_images()
    for name, im in props.items():
        im.save(ASSETS / "decor" / f"{name}.png")
    tables = []
    for n, kind in MODERN_CBD_VARIANTS:
        fac, wins = FACADES[kind]()
        wall = fac.crop(0, 0, 480, WALL_H)
        ground = ground_overlay(kind, fac)
        wall.save(ASSETS / "decor" / f"cbd_wall_v{n}.png")
        ground.save(ASSETS / "decor" / f"cbd_ground_v{n}.png")
        rects = to_rects(wins)
        tables.append(rects)
        (ASSETS / "maps" / f"modern_cbd_v{n}.json").write_text(
            json.dumps(build_map(kind, used, cells, props), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if preview:
            for night in (False, True):
                mock(kind, wall, ground, sheet, used, cells, props, rects, night).scaled(2).save(CAND / f"_final_{'night' if night else 'day'}_v{n}.png")
    WINDOWS_TS.write_text(windows_ts(tables), encoding="utf-8")
    print(f"modern_cbd assets written to {ASSETS} ({len(used)} tiles, windows {[len(t) for t in tables]})")


if __name__ == "__main__":
    main()

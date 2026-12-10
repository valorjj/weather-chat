#!/usr/bin/env python3
"""R18: subway_platform(지하 승강장, 30x20) 템플릿 정식 조립 (ADR-120·122, docs/10-regions.md §17~18). 표준 라이브러리만, 결정적(재실행 바이트 동일).

R17 후보(tools/build_subway_platform_candidates.py 의 코드 그림)에서 정식 에셋과 맵을 만든다. PixelLab 호출 없음(열차 옆면도 코드판).

노선색은 **마젠타 키 3색**(M0 #FF00FF 기본 / M1 #C800C8 어둡게 / M2 #FF96FF 밝게)으로만 남긴다. 클라이언트(client/src/game/subwayTint.ts)가 장소에 들어갈 때
그 장소의 대표 노선색으로 캔버스에서 한 번 바꾼다. 밝은 노선(9호선 등)의 바닥 안전선·승차 위치 표시는 그쪽에서 진한 음영으로 바꾼다(ADR-122).

ADR-122: 바닥 기둥 4개 없음(승강장 기둥은 위쪽 스크린도어 줄에 납작하게 그려져 있음), 왼쪽 벽 가까이 출입구 안내판 1개(그림 없음, 클라이언트가 장소마다 그림: entrance_sign 슬롯),
벤치 6개(가운데 줄 4 + 아래 2, 서로 한 칸 이상 띄움), 자판기 1·쓰레기통 1, 아래 벽 'EXIT ↓' 표시.

출력:
  tiles/subway_tiles.png          바닥 타일(가로 16*6): 석재 슬랩 위상 2 x 변형 3. gid = 1 + 위상*3 + 변형
  decor/subway_shell.png          480x320 투명 껍데기(위쪽 벽·스크린도어·전광판 틀·점자블록·안전선·좌우·아래 벽, 노선색 키). 바닥 그림(depth 2)
  maps/subway_platform_v0.json    30x20 Tiled 맵 (전광판·이름판 슬롯 확대·스폰 8·게시판·거치대 6, 차도 연출 없음)
실행: python3 tools/build_subway_platform.py
"""
import json
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_subway_platform_candidates as C  # noqa: E402
from build_subway_platform_candidates import H, M0, M1, M2, W, Img, hsh  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
COLS, ROWS = 30, 20
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(다른 맵과 같은 값)

# ── 배치(타일 단위, ADR-122) ─────────────────────────────────────────
SPAWN_TILES = [(5, 18), (8, 18), (11, 18), (14, 18), (15, 18), (20, 18), (23, 18), (26, 18)]
BOARD_TILE = (14, 5)
PROP_STANDS = [("UMBRELLA", 4, 5), ("MUFFLER", 7, 5), ("GLOVES", 10, 5), ("LIGHT_JACKET", 18, 5), ("HEAVY_COAT", 21, 5), ("MASK_OR_TISSUE", 24, 5)]
BENCHES = [(7, 11), (12, 11), (17, 11), (22, 11), (8, 15), (18, 15)]  # 왼쪽 위 칸(64x16 = 4칸 폭). 위 4개는 기둥 자리였던 가운데 줄
BENCH_W = 4
VENDING = (28, 7)   # 16x32, 밑동 칸 (28, 8)
TRASH = (28, 10)    # 16x16
ENTRANCE_SIGN = (32, 96, 48, 96)  # 출입구 안내판 슬롯(x, y, w, h). 바닥 = y+h = 밑동 줄(칸 행 11) 아래 가장자리. 밑동 칸 (2..4, 11)만 막는다
BILLBOARD_RECT = (362, 2, 116, 36)
PLACE_SIGN_RECT = (112, 2, 248, 50)  # 판 본체 164 + 양옆 띠 40x2 = 244 폭이 들어가고 오른쪽 끝(360)이 전광판 틀(x360~)과 겹치지 않는다


# ---------------------------------------------------------------- 바닥 타일(슬랩 32x16 엇갈림을 16x16 6장으로)
def floor_tile(phase, variant):
    """phase 0 = 슬랩 왼쪽 반, 1 = 오른쪽 반. 밝기 변형 3. 후보 C.floor_pixel 과 같은 색·줄눈 규칙."""
    im = Img(16, 16)
    for ly in range(16):
        for lx in range(16):
            xx = lx + 16 * phase
            base = [(224, 220, 208), (218, 214, 202), (228, 224, 212)][variant]
            if ly == 15 or xx == 31:
                base = (198, 193, 180)
            elif ly == 0 or xx == 0:
                base = (234, 231, 222)
            elif hsh(lx + 5 * phase, ly + 3 * variant, 11) % 29 == 0:
                base = (206, 201, 188)
            im.put(lx, ly, base + (255,))
    return im


def tileset_sheet():
    sheet = Img(16 * 6, 16)
    for phase in (0, 1):
        for v in range(3):
            sheet.blit(floor_tile(phase, v), (phase * 3 + v) * 16, 0)
    return sheet


def ground_gids():
    out = []
    for r in range(ROWS):
        off = (r % 2) * 16
        for c in range(COLS):
            x = c * 16 + off
            out.append(1 + ((x % 32) // 16) * 3 + hsh(x // 32, r) % 3)
    return out


# ---------------------------------------------------------------- 껍데기(노선색 키 포함)
def build_shell():
    """위쪽 벽·스크린도어·행선 전광판 줄·전광판 틀·점자블록·노선색 안전선·좌우 벽·아래 벽(EXIT ↓). 바닥 석재는 타일이 그린다(껍데기는 투명)."""
    im = Img(W, H)
    im.blit(C.wall_top(C.back_layer("code")), 0, 0)
    C.tactile_and_line(im)
    C.side_and_bottom_walls(im)
    im.blit(C.led_housing(), 360, 0)
    return im


def key_stats(im):
    """키 3색 개수와, 키에 가깝지만 정확히 같지 않은 색(복구 불가능한 번짐)이 없는지"""
    keys = {M0: 0, M1: 0, M2: 0}
    near = 0
    for row in im.p:
        for c in row:
            if c in keys:
                keys[c] += 1
            elif c[3] and c[1] < min(c[0], c[2]) - 60 and abs(c[0] - c[2]) < 60:  # 마젠타 계열(초록이 빨강·파랑보다 훨씬 낮음)
                near += 1
    return keys, near


# ---------------------------------------------------------------- 맵 JSON
def tiles_of(x, y, w, h):
    return [(tx, ty) for ty in range(y // 16, (y + h) // 16) for tx in range(x // 16, (x + w) // 16)]


def blocked_tiles():
    blocked = set()
    for r in range(ROWS):
        for c in range(COLS):
            if c in (0, COLS - 1) or r == ROWS - 1 or r < 4:  # 위 4줄(벽·스크린도어)·좌우 1열·아래 1줄
                blocked.add((c, r))
    for bx, by in BENCHES:
        blocked.update((bx + i, by) for i in range(BENCH_W))
    sx, sy, sw, sh = ENTRANCE_SIGN
    blocked.update((tx, (sy + sh) // 16 - 1) for tx in range(sx // 16, (sx + sw) // 16))  # 안내판은 밑동 줄만(ADR-122)
    blocked.add((VENDING[0], VENDING[1] + 1))
    blocked.add(TRASH)
    return blocked


def check_layout(blocked):
    """스폰·게시판·거치대·모든 벤치 앞 칸이 스폰 0에서 BFS 로 닿고, 벤치 사이는 한 칸 이상 띄운다."""
    seen, q = {SPAWN_TILES[0]}, deque([SPAWN_TILES[0]])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and 0 <= n[0] < COLS and 0 <= n[1] < ROWS and n not in blocked:
                seen.add(n)
                q.append(n)
    for s in SPAWN_TILES:
        assert s in seen, f"스폰 {s} 도달 불가"
    for bx, by in BENCHES:
        for i in range(BENCH_W):
            assert (bx + i, by + 1) in seen, f"벤치 ({bx + i},{by}) 앞 칸 도달 불가"
            assert (bx + i, by) in blocked and (bx + i, by) not in seen
    spans = sorted((by, bx, bx + BENCH_W) for bx, by in BENCHES)
    for (y1, a1, b1), (y2, a2, b2) in zip(spans, spans[1:]):
        if y1 == y2:
            assert a2 - b1 >= 1, f"벤치 사이가 한 칸 미만: {(a1, y1)} {(a2, y2)}"
    assert len(BENCHES) == 6
    for _n, tx, ty in PROP_STANDS + [("board", *BOARD_TILE)]:
        assert (tx, ty) not in blocked and (tx, ty) in seen


def build_map():
    ground = ground_gids()
    blocked = blocked_tiles()
    check_layout(blocked)
    collision = [COLLISION_GID if (c, r) in blocked else 0 for r in range(ROWS) for c in range(COLS)]
    objects, nid = [], 1

    def add(name, typ, x, y, w=16, h=16):
        nonlocal nid
        objects.append({"id": nid, "name": name, "type": typ, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True})
        nid += 1

    for i, (tx, ty) in enumerate(SPAWN_TILES):
        add(f"spawn_{i + 1}", "spawn", tx * 16, ty * 16)
    add("board", "board", BOARD_TILE[0] * 16, BOARD_TILE[1] * 16)
    for name, tx, ty in PROP_STANDS:
        add(name, "prop_stand", tx * 16, ty * 16)
    add("subway_shell", "decor_image", 0, 0, W, H)
    for bx, by in BENCHES:
        add("bench", "decor_image", bx * 16, by * 16, BENCH_W * 16, 16)
    add("vending", "decor_image", VENDING[0] * 16, VENDING[1] * 16, 16, 32)
    add("trash_bin", "decor_image", TRASH[0] * 16, TRASH[1] * 16, 16, 16)
    add("entrance_sign", "entrance_sign", *ENTRANCE_SIGN)
    add("billboard", "billboard", *BILLBOARD_RECT)
    add("place_sign", "place_sign", *PLACE_SIGN_RECT)  # 차도·bus_lane·crosswalk·taxi_bay 는 없다(ADR-088: 버스·택시·신호등이 나오지 않는다)
    return {
        "compressionlevel": -1, "height": ROWS, "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": COLS, "height": ROWS, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": ground},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": COLS, "height": ROWS, "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": COLS, "height": ROWS, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [0] * (COLS * ROWS)},
        ],
        "nextlayerid": 5, "nextobjectid": nid, "orientation": "orthogonal", "renderorder": "right-down", "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [{"columns": 6, "firstgid": 1, "image": "../tiles/subway_tiles.png", "imageheight": 16, "imagewidth": 96, "margin": 0,
                      "name": "subway_tiles", "spacing": 0, "tilecount": 6, "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": COLS,
    }


def main():
    for d in ("tiles", "decor", "maps"):
        (ASSETS / d).mkdir(parents=True, exist_ok=True)
    tileset_sheet().save(ASSETS / "tiles" / "subway_tiles.png")
    shell = build_shell()
    keys, near = key_stats(shell)
    assert near == 0, f"키에 가까운 번진 색이 {near}칸 있다"
    shell.save(ASSETS / "decor" / "subway_shell.png")
    (ASSETS / "maps" / "subway_platform_v0.json").write_text(json.dumps(build_map(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"subway_platform assets written to {ASSETS} (키 M0/M1/M2 = {keys[M0]}/{keys[M1]}/{keys[M2]})")


if __name__ == "__main__":
    main()

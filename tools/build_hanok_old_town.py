#!/usr/bin/env python3
"""T68: hanok_old_town(옛스러운 광화문·종로) 템플릿 정식 조립 (ADR-141·142, docs/10-regions.md §16). 표준 라이브러리만, 결정적(재실행 바이트 동일).

T67 후보(tools/third_party/pixellab_hanok_old_town/candidates/ 의 raw_*)와 T68 재생성본(raw_gate_roof_l·raw_hanok_row_r·raw_pine_l·raw_pine_s)을 가져와
게임 에셋 규칙(docs/06-assets-2d.md)대로 client/public/assets/ 에 쓴다. PixelLab 호출 없음(원본은 이미 받아 둠). 이름판·전광판 글씨는 게임이 갈무리11로 그린다(여기서는 그리지 않는다).

출력:
  tiles/hanok_tiles.png                  바닥 타일 박석 3종(가로 16*3). gid = index + 1. 바닥 레이어는 모든 변형이 같다(박석)
  decor/hanok_wall_v{0,1,2}.png          480x64 위쪽 외벽 띠(하늘·산·궁궐 돌담·문 지붕·한옥 지붕선). 이름판 슬롯(152,0,176,66)·전광판 슬롯(362,2,116,36)이 앞에 걸린다
  decor/hanok_glow_v{0,1,2}.png          480x80 밤 불빛(담장 조명·문·한옥 창)을 미리 구운 덧그림(더하기 합성). 이름판 슬롯 영역은 마스크해서 판 위로 번지지 않는다(T67 남은 이슈 3)
  decor/hanok_ground_v{0,1,2}.png        480x256(y=64부터) 가운데 판석 길·자갈 마당. 변형마다 바닥 모양이 달라 타일 레이어(공통) 위에 깔리는 그림으로 둔다(ADR-142)
  decor/hanok_{lantern,haetae,pine_l,pine_s,jars}.png, decor/bench_stone.png   소품(16 배수 캔버스, 아래 가운데 맞춤)
  maps/hanok_old_town_v{0,1,2}.json      30x20 Tiled 맵 (station_cross 와 같은 연출 슬롯: 전광판·이름판·스폰·거치대; 차도·버스 차선·횡단보도·택시 베이 없음)
  ../../src/game/hanokNight.ts           청사초롱 불빛 위치(자동 생성)
실행: python3 tools/build_hanok_old_town.py [--preview]   (--preview: 확인용 목업 2배 확대본을 candidates/_final_{day,night}_v{n}.png 에도 쓴다)
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import OUTLINE, Img, hsh  # noqa: E402
from map_variants import HANOK_OLD_TOWN_VARIANTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
NIGHT_TS = ROOT / "client" / "src" / "game" / "hanokNight.ts"
CAND = ROOT / "tools" / "third_party" / "pixellab_hanok_old_town" / "candidates"
W, H = 30, 20
PW, PH = 480, 320
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(다른 템플릿과 같은 값)
WALL_H = 64
GLOW_H = 80
BILLBOARD_RECT = (362, 2, 116, 36)
PLACE_SIGN_RECT = (152, 0, 176, 66)  # 위쪽 외벽 앞 가운데(ADR-119). station_cross(tools/gen_placeholder_assets.py)와 같아야 한다
SPAWN_TILES = [(x, 18) for x in (5, 8, 11, 14, 15, 20, 23, 26)]
BOARD_TILE = (14, 5)
STAND_TILES = [(4, 5), (7, 5), (10, 5), (18, 5), (21, 5), (24, 5)]
PROP_STANDS = ["UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE"]


def px(*c):
    return tuple(c) + (255,)


def raw(name):
    return Img.load(CAND / f"raw_{name}_try1.png")


def crop(im):
    xs = [x for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    ys = [y for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    return im.crop(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


def pad_canvas(im, cw=None, ch=None):
    """16 배수 캔버스(기본: 올림)에 아래·가운데 맞춤으로 놓는다(밑동이 마지막 타일 행에 오도록). 놓은 위치(x, y)도 돌려준다."""
    cw = cw or -(-im.w // 16) * 16
    ch = ch or -(-im.h // 16) * 16
    out = Img(cw, ch)
    ox, oy = (cw - im.w) // 2, ch - im.h
    out.blit(im, ox, oy)
    return out, ox, oy


def shadow(im, cx, bottom, rx, ry=3, a=70):
    """바닥에 깔리는 반투명 타원 그림자(스프라이트 아래·투명 칸에만). 그린 뒤 스프라이트를 blit 한다."""
    for y in range(bottom - ry, bottom + 1):
        for x in range(cx - rx, cx + rx + 1):
            if ((x - cx) / rx) ** 2 + ((y - (bottom - ry // 2)) / ry) ** 2 <= 1.0 and 0 <= x < im.w and 0 <= y < im.h and im.p[y][x][3] == 0:
                im.p[y][x] = (24, 20, 34, a)


# ---------------------------------------------------------------- 하늘·산 능선(위쪽 외벽 띠 뒤)
def sky_band():
    im = Img(PW, WALL_H)
    for y in range(WALL_H):
        t = y / 63
        im.rect(0, y, PW, 1, px(int(140 + 70 * t), int(196 + 30 * t), int(238 + 8 * t)))
    for x in range(PW):  # 먼 산(일반 능선)
        top = 22 + int(9 * math.sin(x / 53.0) + 5 * math.sin(x / 19.0 + 1))
        for y in range(top, WALL_H):
            im.put(x, y, px(138, 176, 168) if y > top else px(112, 150, 146))
    for x in range(PW):  # 가까운 산
        top = 36 + int(5 * math.sin(x / 31.0 + 2) + 3 * math.sin(x / 11.0))
        for y in range(top, WALL_H):
            im.put(x, y, px(92, 138, 112) if y > top else px(70, 112, 94))
    return im


# ---------------------------------------------------------------- 궁궐 돌담(64px 높이, 가로 w)
def palace_wall(w):
    """위에서부터: 기와 지붕(y32~44) / 담 몸(44~56 황토 줄무늬) / 화강암 쌓은 기단(56~64)."""
    im = Img(w, WALL_H)
    for x in range(w):
        for y in range(32, 41):
            c = [px(96, 104, 124), px(80, 88, 108), px(66, 74, 94), px(66, 74, 94), px(56, 62, 80), px(56, 62, 80), px(48, 54, 72), px(48, 54, 72), px(40, 44, 60)][y - 32]
            if y in (34, 35, 37) and x % 4 == 0:
                c = px(100, 108, 126)
            im.put(x, y, c)
        im.put(x, 41, px(34, 36, 50))  # 처마 끝 막새(둥근 기와 머리)
        im.put(x, 42, px(150, 150, 158) if x % 4 in (1, 2) else px(70, 76, 94))
        im.put(x, 43, px(36, 38, 52) if x % 4 in (1, 2) else px(60, 52, 48))
        for y in range(44, 56):  # 담 몸: 황토색 + 가로 줄
            c = px(206, 168, 124) if (y - 44) % 6 < 5 else px(176, 138, 100)
            if hsh(x // 2, y) % 17 == 0:
                c = px(190, 152, 110)
            im.put(x, y, c)
        for y in range(56, 64):  # 기단: 화강암 켜(켜마다 16칸, 어긋나게)
            row = (y - 56) // 4
            off = 8 if row else 0
            c = [px(176, 172, 164), px(158, 154, 148), px(142, 138, 134)][hsh(((x + off) // 16), row) % 3]
            if (y - 56) % 4 == 3 or (x + off) % 16 == 0:
                c = px(104, 100, 100)
            elif (y - 56) % 4 == 0:
                c = px(196, 192, 184)
            im.put(x, y, c)
    return im


def wall_lamp(im, x):
    """담장 처마 밑 조명 기구: 짧은 받침대 + 따뜻한 등(밤에는 hanok_glow 가 이 자리를 밝힌다)."""
    im.rect(x, 53, 1, 3, px(48, 40, 44))
    im.rect(x - 1, 56, 3, 3, px(60, 46, 40))
    im.rect(x, 57, 1, 1, px(255, 240, 196))


# 한옥 지붕선 원본(240x48) 안의 창 중심 [x, y](원본 좌표, 눈으로 확인). 외벽 띠에서는 아래쪽 정렬(y + 16)
ROW_WINDOWS = [(42, 31), (57, 31), (105, 31), (129, 31), (210, 31), (9, 31)]
ROW_R_WINDOWS = [(43, 35), (85, 17), (97, 17), (109, 17), (85, 35), (97, 35), (126, 35), (174, 35)]
GATE_CX = {"palace": [76, 404], "mixed": [70]}
LAMP_XS = list(range(16, PW, 32))


def wall_parts(kind):
    """외벽 띠 그림(480x64)과 밤 불빛 목록 {lamps: [(x, y)], doors: [(x, y)], windows: [(x, y)]} (외벽 띠 좌표)."""
    band = sky_band()
    parts = {"lamps": [], "doors": [], "windows": []}
    row, row_r, gate = raw("hanok_row"), raw("hanok_row_r"), crop(raw("gate_roof_l"))

    def hanok(img, x0, wins):
        band.blit(img, x0, WALL_H - img.h)
        parts["windows"] += [(x0 + x, WALL_H - img.h + y) for x, y in wins]

    def palace(width):
        band.blit(palace_wall(width), 0, 0)
        for x in LAMP_XS:
            if x < width:
                wall_lamp(band, x)
                parts["lamps"].append((x, 58))

    def gates(cxs):
        for cx in cxs:
            band.blit(gate, cx - gate.w // 2, WALL_H - gate.h)
            parts["doors"].append((cx, 50))

    if kind == "palace":
        palace(PW)
        gates(GATE_CX["palace"])
    elif kind == "hanok":
        hanok(row, 0, ROW_WINDOWS)
        hanok(row_r, 240, ROW_R_WINDOWS)
    else:
        palace(240)
        gates(GATE_CX["mixed"])
        hanok(row, 240, ROW_WINDOWS)
    return band, parts


# ---------------------------------------------------------------- 밤 불빛(더하기 합성용 RGBA): 이름판 슬롯은 마스크
GLOW_GAIN = 2.4


def glow_image(parts):
    sx0, sy0, sw, sh = PLACE_SIGN_RECT
    acc = [[[0.0, 0.0, 0.0, 0.0] for _ in range(PW)] for _ in range(GLOW_H)]  # r*k, g*k, b*k, k 합

    def add(cx, cy, r, col, a):
        for y in range(max(0, cy - r), min(GLOW_H, cy + r + 1)):
            for x in range(max(0, cx - r), min(PW, cx + r + 1)):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r:
                    k = a * (1 - d / r) ** 1.6
                    o = acc[y][x]
                    o[0] += col[0] * k; o[1] += col[1] * k; o[2] += col[2] * k; o[3] += k

    def hits_slot(cx, cy, r):
        return cx + r > sx0 and cx - r < sx0 + sw and cy - r < sy0 + sh  # 슬롯 사각형과 원이 겹치는가(원은 사각형으로 어림)

    for (x, y) in parts["lamps"]:
        if not hits_slot(x, y, 20):
            add(x, y, 20, (255, 190, 110), 0.7)
    for (x, y) in parts["doors"]:
        if not hits_slot(x, y, 16):
            add(x, y, 16, (255, 176, 96), 0.75)
    for (x, y) in parts["windows"]:
        if not hits_slot(x, y, 11):
            add(x, y, 11, (255, 206, 120), 0.95)
    out = Img(PW, GLOW_H)
    for y in range(GLOW_H):
        for x in range(PW):
            r, g, b, k = acc[y][x]
            if k > 0.004:
                a = min(1.0, k * GLOW_GAIN)
                out.p[y][x] = (int(r / k), int(g / k), int(b / k), int(a * 255))
    for (x, y) in parts["windows"]:  # 켜진 창 살(밝은 속 4x3)
        if not hits_slot(x, y, 11):
            for yy in range(y - 1, y + 2):
                for xx in range(x - 2, x + 2):
                    if 0 <= yy < GLOW_H:
                        out.p[yy][xx] = (255, 232, 150, 235)
    return out


# ---------------------------------------------------------------- 바닥 타일(16x16)과 변형별 바닥 그림
STONE = [px(188, 182, 170), px(180, 174, 162), px(196, 190, 178)]
JOINT = px(132, 126, 118)
PAVE = [px(210, 204, 192), px(204, 198, 186), px(216, 210, 198)]
GRAVEL = [px(190, 178, 158), px(182, 170, 150), px(196, 184, 164)]


def slab_tile(v):
    """박석: 16x8 판석을 한 줄씩 어긋나게(타일 이음매 없음)."""
    im = Img(16, 16)
    for y in range(16):
        row = y // 8
        for x in range(16):
            c = STONE[hsh(x // 8, row, v) % 3]
            h = hsh(x, y, v + 7) % 29
            if h == 0:
                c = px(160, 154, 144)
            elif h == 1:
                c = px(214, 208, 196)
            if y % 8 == 7:
                c = JOINT
            if (row == 0 and x == 0) or (row == 1 and x == 8):
                c = JOINT
            elif y % 8 == 0:
                c = px(206, 200, 188)
            im.put(x, y, c)
    return im


def pave_tile(v):
    """가운데 길(어도): 반듯한 16x16 판석, 윗·왼쪽 밝은 테두리."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            c = PAVE[hsh(v, 3) % 3]
            h = hsh(x, y, v + 3) % 31
            if h == 0:
                c = px(176, 170, 160)
            elif h == 1:
                c = px(226, 220, 208)
            if x == 0 or y == 0:
                c = JOINT
            elif x == 1 or y == 1:
                c = px(226, 222, 212)
            im.put(x, y, c)
    return im


def gravel_tile(v):
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            c = GRAVEL[hsh(x // 3, y // 3, v) % 3]
            h = hsh(x, y, v + 13) % 23
            if h == 0:
                c = px(146, 134, 116)
            elif h in (1, 2):
                c = px(208, 198, 178)
            im.put(x, y, c)
    return im


def grid_a():
    g = [["S"] * 30 for _ in range(20)]
    for r in range(4, 20):
        for c in range(11, 19):
            g[r][c] = "P"
    for r in (12, 13):
        g[r] = ["P"] * 30
    for r in range(4, 8):
        for c in list(range(0, 8)) + list(range(22, 30)):
            g[r][c] = "G"
    return g


def grid_b():
    g = [["S"] * 30 for _ in range(20)]
    for r in range(4, 20):
        for c in range(12, 18):
            g[r][c] = "P"
    for r in range(4, 9):
        for c in list(range(0, 9)) + list(range(21, 30)):
            g[r][c] = "G"
    for r in range(14, 20):
        for c in list(range(0, 5)) + list(range(25, 30)):
            g[r][c] = "G"
    return g


def grid_c():
    g = [["S"] * 30 for _ in range(20)]
    for r in range(4, 10):
        for c in range(7, 23):
            g[r][c] = "P"
    for r in range(10, 20):
        for c in range(11, 19):
            g[r][c] = "P"
    for r in range(4, 20):
        for c in list(range(0, 4)) + list(range(26, 30)):
            g[r][c] = "G"
    return g


GRIDS = {"A": grid_a, "B": grid_b, "C": grid_c}
SHADE_ALPHA = [90, 70, 50, 36, 24, 16, 10, 6]  # 담 밑(4행 위쪽 8px)에 드리우는 그림자


def ground_overlay(grid):
    """480x256(y=64부터 4~19행). 판석 길(P)·자갈(G) 칸만 그리고(박석 S 칸은 타일 레이어가 보인다) 길 가장자리에 어두운 줄, 4행 위쪽에 담 그림자."""
    im = Img(PW, 256)
    for r in range(4, 20):
        for c in range(30):
            t = grid[r][c]
            if t == "S":
                continue
            v = hsh(c, r) % 3
            tile = pave_tile(v) if t == "P" else gravel_tile(v)
            im.blit(tile, c * 16, (r - 4) * 16)
            for dx, dy, ex, ey, ew, eh in ((0, -1, 0, 0, 16, 1), (0, 1, 0, 15, 16, 1), (-1, 0, 0, 0, 1, 16), (1, 0, 15, 0, 1, 16)):
                nc, nr = c + dx, r + dy
                if 4 <= nr < 20 and 0 <= nc < 30 and grid[nr][nc] != t:
                    im.rect(c * 16 + ex, (r - 4) * 16 + ey, ew, eh, px(112, 106, 98))
    for y, a in enumerate(SHADE_ALPHA):
        for x in range(PW):
            o = im.p[y][x]
            if o[3] == 0:
                im.p[y][x] = (20, 16, 24, a)
            else:
                k = 1 - a / 255
                im.p[y][x] = (int(o[0] * k), int(o[1] * k), int(o[2] * k), 255)
    return im


# ---------------------------------------------------------------- 소품 그림
def planter_bed(w):
    """소나무 아래 화강암 테두리 화단 w x14: 이끼 낀 흙 + 돌."""
    im = Img(w, 14)
    im.rect(0, 2, w, 12, OUTLINE)
    im.rect(1, 3, w - 2, 10, px(150, 142, 128))
    for y in range(4, 11):
        for x in range(2, w - 2):
            im.put(x, y, px(120, 100, 78) if hsh(x, y) % 5 else px(96, 124, 70))
    im.rect(1, 3, w - 2, 1, px(206, 202, 192))
    im.rect(1, 12, w - 2, 1, px(116, 110, 104))
    for x in (w // 6, w // 2, w - w // 6 - 4):
        im.rect(x, 6, 4, 3, OUTLINE)
        im.rect(x + 1, 6, 2, 2, px(170, 166, 158))
    return im


def pine_in_bed(raw_name, cw, ch, bed_w):
    """PixelLab 소나무를 화단 위에 얹어 cw x ch 캔버스(아래·가운데)에 놓는다. 뿌리는 화단 흙 속(윗 6px)에 묻힌다."""
    out = Img(cw, ch)
    bed = planter_bed(bed_w)
    out.blit(bed, (cw - bed_w) // 2, ch - bed.h)
    tree = crop(raw(raw_name))
    out.blit(tree, (cw - tree.w) // 2, ch - bed.h + 6 - tree.h)
    return out


def stone_bench():
    """돌 벤치 32x16: 두 다리 + 화강암 상판. 밑동(맨 아랫줄)이 앉는 칸의 윗줄이다."""
    im = Img(32, 16)
    im.rect(2, 10, 6, 6, OUTLINE); im.rect(3, 10, 4, 5, px(150, 146, 140))
    im.rect(24, 10, 6, 6, OUTLINE); im.rect(25, 10, 4, 5, px(150, 146, 140))
    im.rect(0, 2, 32, 9, OUTLINE)
    im.rect(1, 3, 30, 7, px(184, 180, 172))
    im.rect(1, 3, 30, 2, px(214, 210, 202))
    im.rect(1, 9, 30, 1, px(140, 136, 130))
    for x in (6, 15, 24):
        im.put(x, 6, px(160, 156, 148))
    return im


def jar_cluster():
    """옹기 3개 24x20."""
    im = Img(24, 20)
    for (x, w, h) in ((0, 10, 12), (9, 8, 9), (15, 9, 14)):
        y = 20 - h
        im.rect(x, y + 2, w, h - 2, OUTLINE)
        im.rect(x + 1, y + 3, w - 2, h - 4, px(150, 92, 56))
        im.rect(x + 1, y + 3, 2, h - 4, px(186, 122, 76))
        im.rect(x + 1, y, w - 2, 3, OUTLINE); im.rect(x + 2, y + 1, w - 4, 1, px(112, 68, 44))
        im.rect(x + 1, y + 6, w - 2, 1, px(112, 68, 44))
    return im


LANTERN_HEAD_IN_CROP = (15, 10)  # 크롭한 청사초롱 그림 안 불빛 위치(T67 후보에서 확인한 값)


def prop_images():
    """이름 → 그림. 두 번째 값은 청사초롱 불빛 위치(캔버스 좌표)."""
    p = {}
    lan = crop(raw("lantern_post"))
    c, ox, oy = pad_canvas(lan, 32, 48)
    sh = Img(32, 48)
    shadow(sh, ox + lan.w // 2, 47, 10)
    sh.blit(lan, ox, oy)
    p["hanok_lantern"] = sh
    head = (LANTERN_HEAD_IN_CROP[0] + ox, LANTERN_HEAD_IN_CROP[1] + oy)
    st = crop(raw("haetae_statue"))
    _, ox, oy = pad_canvas(st, 32, 48)
    sh = Img(32, 48)
    shadow(sh, ox + st.w // 2, 47, 12)
    sh.blit(st, ox, oy)
    p["hanok_haetae"] = sh
    p["hanok_pine_l"] = pine_in_bed("pine_l", 64, 80, 52)
    p["hanok_pine_s"] = pine_in_bed("pine_s", 48, 64, 40)
    jars = jar_cluster()
    _, ox, oy = pad_canvas(jars, 32, 32)
    sh = Img(32, 32)
    shadow(sh, ox + jars.w // 2, 31, 12)
    sh.blit(jars, ox, oy)
    p["hanok_jars"] = sh
    p["bench_stone"] = stone_bench()
    return p, head


# 밑동 줄에서 막는 칸: 'all' = 가로 전체 / 'auto' = 맨 아래 두 줄에 불투명 픽셀이 있는 칸
def base_tiles(name, im):
    if name != "hanok_lantern":
        return list(range(im.w // 16))
    cols = sorted({x // 16 for y in (im.h - 3, im.h - 2) for x in range(im.w) if im.p[y][x][3] > 120})
    return cols


# ---------------------------------------------------------------- 배치: (이름, 왼쪽 위 칸 x, 밑동(맨 아래 칸) 행)
LAYOUTS = {
    # A 돌담길: 가운데 어도 양옆 해태, 사거리 모양 길, 모서리 소나무 화단
    "A": [
        ("hanok_haetae", 11, 8), ("hanok_haetae", 17, 8),
        ("hanok_lantern", 9, 11), ("hanok_lantern", 19, 11), ("hanok_lantern", 4, 16), ("hanok_lantern", 26, 16),
        ("hanok_pine_l", 1, 7), ("hanok_pine_l", 25, 7), ("hanok_pine_s", 1, 17),
        ("bench_stone", 6, 13), ("bench_stone", 22, 13), ("bench_stone", 9, 17),
    ],
    # B 한옥 골목: 좁은 판석 길 양쪽 가로등, 옹기, 작은 소나무
    "B": [
        ("hanok_lantern", 1, 8), ("hanok_lantern", 27, 8), ("hanok_lantern", 10, 12), ("hanok_lantern", 18, 12),
        ("hanok_lantern", 10, 17), ("hanok_lantern", 18, 17),
        ("hanok_jars", 2, 6), ("hanok_jars", 26, 6), ("hanok_jars", 2, 16), ("hanok_jars", 26, 16),
        ("hanok_pine_s", 4, 7), ("hanok_pine_s", 23, 7),
        ("bench_stone", 7, 13), ("bench_stone", 21, 13),
    ],
    # C 혼합: 넓은 앞마당, 해태 하나, 양쪽 소나무
    "C": [
        ("hanok_haetae", 8, 10),
        ("hanok_lantern", 6, 6), ("hanok_lantern", 22, 6), ("hanok_lantern", 10, 14), ("hanok_lantern", 18, 14),
        ("hanok_pine_l", 1, 9), ("hanok_pine_l", 25, 9), ("hanok_pine_s", 3, 17),
        ("bench_stone", 5, 13), ("bench_stone", 21, 13),
    ],
}
SIGN_SLOT_TILES = (9, 0, 21, 5)  # 이름판 슬롯 칸 범위 [x0, y0, x1, y1)


def placed(layout, sizes, props):
    """배치표 → [(이름, 왼쪽 위 칸 x, y, 가로 px, 세로 px, 막는 칸 목록)]"""
    out = []
    for name, tx, base in LAYOUTS[layout]:
        w, h = sizes[name]
        assert w % 16 == 0 and h % 16 == 0, f"{name} 크기 {w}x{h} 가 16 배수가 아님"
        ty = base + 1 - h // 16
        blocked = [(tx + dx, base) for dx in base_tiles(name, props[name])]
        out.append((name, tx, ty, w, h, blocked))
    return out


def check_layout(variant, items):
    """겹침·이름판 슬롯·스폰 줄·거치대·가장자리를 검사한다(어기면 AssertionError)."""
    taken = {}
    for name, tx, ty, w, h, blocked in items:
        for t in blocked:
            assert t not in taken, f"v{variant}: {name}{t} 가 {taken[t]} 와 밑동 겹침"
            taken[t] = name
        x0, y0, x1, y1 = SIGN_SLOT_TILES
        tw, th = w // 16, h // 16
        assert tx + tw <= x0 or tx >= x1 or ty + th <= y0 or ty >= y1, f"v{variant}: {name} 가 이름판 슬롯과 겹침"
        assert tx >= 0 and tx + tw <= W and ty >= 0, f"v{variant}: {name} 가 화면 밖"
        for (bx, by) in blocked:
            assert 1 <= bx < W - 1 and 5 <= by <= 17, f"v{variant}: {name} 밑동 {(bx, by)} 가 걷는 영역 밖"
    for s in SPAWN_TILES + STAND_TILES + [BOARD_TILE]:
        assert s not in taken, f"v{variant}: 스폰·거치대·게시판 {s} 가 {taken[s]} 에 막힘"


# ---------------------------------------------------------------- 맵 JSON
def build_map(variant, ground_cells, items, sizes):
    collision = []
    for y in range(H):
        for x in range(W):
            collision.append(COLLISION_GID if (x in (0, W - 1) or y == H - 1 or y < 5) else 0)  # 외벽 띠·담 밑 4행·좌우·아래 가장자리는 통행 불가
    for _n, _tx, _ty, _w, _h, blocked in items:
        for bx, by in blocked:
            collision[by * W + bx] = COLLISION_GID
    objects, nid = [], 1

    def add(name, typ, x, y, w=16, h=16):
        nonlocal nid
        objects.append({"id": nid, "name": name, "type": typ, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True})
        nid += 1

    for i, (tx, ty) in enumerate(SPAWN_TILES):
        add(f"spawn_{i + 1}", "spawn", tx * 16, ty * 16)
    add("board", "board", BOARD_TILE[0] * 16, BOARD_TILE[1] * 16)
    for name, (tx, ty) in zip(PROP_STANDS, STAND_TILES):
        add(name, "prop_stand", tx * 16, ty * 16)
    add(f"hanok_wall_v{variant}", "decor_image", 0, 0, PW, WALL_H)
    add(f"hanok_ground_v{variant}", "decor_image", 0, 64, PW, 256)
    for name, tx, ty, w, h, _b in items:
        add(name, "decor_image", tx * 16, ty * 16, w, h)
    add("billboard", "billboard", *BILLBOARD_RECT)
    add("place_sign", "place_sign", *PLACE_SIGN_RECT)  # 차도·bus_lane·crosswalk·taxi_bay 오브젝트는 없다(ADR-088: 버스·택시·신호등이 나오지 않는다)
    return {
        "compressionlevel": -1, "height": H, "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": ground_cells},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [0] * (W * H)},
        ],
        "nextlayerid": 5, "nextobjectid": nid, "orientation": "orthogonal", "renderorder": "right-down", "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [{"columns": 3, "firstgid": 1, "image": "../tiles/hanok_tiles.png", "imageheight": 16, "imagewidth": 48, "margin": 0,
                      "name": "hanok_tiles", "spacing": 0, "tilecount": 3, "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": W,
    }


def night_ts(head):
    return (
        "// 자동 생성: tools/build_hanok_old_town.py (T68). 직접 고치지 않는다.\n"
        "// decor/hanok_lantern.png(32x48) 안 청사초롱 불빛 중심. todFx 가 밤 번짐을 여기에 붙인다.\n"
        f"export const HANOK_LANTERN_HEAD = {{ x: {head[0]}, y: {head[1]} }} as const;\n"
    )


# ---------------------------------------------------------------- 확인용 목업(게임 렌더 순서: 바닥 → 바닥 그림 → 외벽 → 소품 y 순). 이름판·전광판은 자리 표시
def mock(variant, wall, glow, overlay, tiles, props, items, head, night):
    scene = Img(PW, PH, (0, 0, 0, 255))
    for r in range(H):
        for c in range(W):
            scene.blit(tiles[hsh(c, r) % 3], c * 16, r * 16)
    scene.blit(overlay, 0, 64)
    scene.blit(wall, 0, 0)
    sx, sy, sw, sh = PLACE_SIGN_RECT
    scene.rect(sx + 6, sy + 18, sw - 12, sh - 20, px(168, 116, 70))  # 현판 자리 표시
    bx, by, bw, bh = BILLBOARD_RECT
    scene.rect(bx, by, bw, bh, px(20, 22, 30))
    draw = [(ty * 16 + h, i, props[n], tx * 16, ty * 16) for i, (n, tx, ty, w, h, _b) in enumerate(items)]
    for _d, _i, img, x, y in sorted(draw, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    if not night:
        return scene
    out = Img(PW, PH, (0, 0, 0, 255))
    for y in range(PH):
        for x in range(PW):
            r, g, b, _ = scene.p[y][x]
            out.p[y][x] = (int(r * 0.34), int(g * 0.40), int(b * 0.62), 255)

    def add_light(x0, y0, img, k):
        for y in range(img.h):
            for x in range(img.w):
                r, g, b, a = img.p[y][x]
                if a and 0 <= x0 + x < PW and 0 <= y0 + y < PH:
                    o = out.p[y0 + y][x0 + x]
                    f = a / 255 * k
                    out.p[y0 + y][x0 + x] = (min(255, int(o[0] + r * f)), min(255, int(o[1] + g * f)), min(255, int(o[2] + b * f)), 255)

    add_light(0, 0, glow, 0.6)
    for n, tx, ty, w, h, _b in items:
        if n == "hanok_lantern":
            cx, cy, rad = tx * 16 + head[0], ty * 16 + head[1], 26
            for y in range(cy - rad, cy + rad + 1):
                for x in range(cx - rad, cx + rad + 1):
                    d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                    if d <= rad and 0 <= x < PW and 0 <= y < PH:
                        k = 0.7 * (1 - d / rad) ** 1.6
                        o = out.p[y][x]
                        out.p[y][x] = (min(255, int(o[0] + 255 * k)), min(255, int(o[1] + 199 * k)), min(255, int(o[2] + 102 * k)), 255)
    return out


def main():
    preview = "--preview" in sys.argv
    for sub in ("decor", "maps", "tiles"):
        (ASSETS / sub).mkdir(parents=True, exist_ok=True)
    tiles = [slab_tile(v) for v in range(3)]
    sheet = Img(48, 16)
    for i, t in enumerate(tiles):
        sheet.blit(t, i * 16, 0)
    sheet.save(ASSETS / "tiles" / "hanok_tiles.png")
    ground_cells = [1 + hsh(c, r) % 3 for r in range(H) for c in range(W)]  # 박석 3종 = gid 1~3, 모든 변형이 같은 바닥
    props, head = prop_images()
    sizes = {n: (im.w, im.h) for n, im in props.items()}
    for name, im in props.items():
        im.save(ASSETS / "decor" / f"{name}.png")
    for variant, kind, grid_key, _plaque, layout in HANOK_OLD_TOWN_VARIANTS:
        items = placed(layout, sizes, props)
        check_layout(variant, items)
        wall, parts = wall_parts(kind)
        glow = glow_image(parts)
        overlay = ground_overlay(GRIDS[grid_key]())
        wall.save(ASSETS / "decor" / f"hanok_wall_v{variant}.png")
        glow.save(ASSETS / "decor" / f"hanok_glow_v{variant}.png")
        overlay.save(ASSETS / "decor" / f"hanok_ground_v{variant}.png")
        (ASSETS / "maps" / f"hanok_old_town_v{variant}.json").write_text(
            json.dumps(build_map(variant, ground_cells, items, sizes), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if preview:
            for tag, night in (("day", False), ("night", True)):
                mock(variant, wall, glow, overlay, tiles, props, items, head, night).scaled(2).save(CAND / f"_final_{tag}_v{variant}.png")
    NIGHT_TS.write_text(night_ts(head), encoding="utf-8")
    print(f"hanok_old_town assets written to {ASSETS}")


if __name__ == "__main__":
    main()

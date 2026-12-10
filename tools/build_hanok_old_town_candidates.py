#!/usr/bin/env python3
"""T67: hanok_old_town(옛스러운 스타일: 광화문·종로) 후보 시안 — 코드로 그리는 것(하늘·산 능선·궁궐 돌담 외벽·박석 바닥·소나무·돌 벤치·화단·옹기·이름판)과
PixelLab 4장(문 지붕·한옥 지붕선·청사초롱 가로등·해태풍 석상)을 합쳐 30x20 목업 3안(A 돌담길형 / B 한옥 골목형 / C 혼합형)을 만든다.
낮·밤 각각 1배·2배, 캐릭터를 얹은 장면, 375px 폭 축소본, 비교 시트(compare_day/night.png)를 낸다. 게임 에셋·코드는 건드리지 않는다.

실행: python3 tools/build_hanok_old_town_candidates.py
입력: tools/third_party/pixellab_hanok_old_town/candidates/raw_*_try*.png (build_hanok_old_town_pixellab.py가 만듦),
      tools/third_party/pixellab_chibi24{,_female}/Idle/rotations/south.png (크기 비교용 캐릭터)
출력: 같은 candidates/ 폴더(hanok_{A,B,C}_*.png, mobile_375.png, compare_*.png, ground_tiles.png, sheet_props.png, layout.json)
표준 라이브러리 + build_riverside_park_candidates의 Img 도우미를 재사용한다. 글자(이름판 한글)와 축소본 저장에만 Pillow를 쓴다(목업 전용).
이름판 글자는 목업에서 시스템 고딕으로 임시 렌더한다. 실제 게임은 갈무리11 비트맵(ADR-119)이다.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import Img, T, OUTLINE, hsh, line, outline_mask, text  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_hanok_old_town" / "candidates"
CHIBI = ROOT / "tools" / "third_party"
RAW = {"gate_roof": 1, "hanok_row": 1, "lantern_post": 1, "haetae_statue": 1}
FONT_PATH = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
W, H = 480, 320


def px(*c):
    return tuple(c) + (255,)


# ---------------------------------------------------------------- 하늘·산 능선(위쪽 외벽 띠 뒤)
def sky_band():
    im = Img(W, 64)
    for y in range(64):
        t = y / 63
        c = px(int(140 + 70 * t), int(196 + 30 * t), int(238 + 8 * t))
        im.rect(0, y, W, 1, c)
    for x in range(W):  # 먼 산(북악산 느낌: 일반 능선)
        top = 22 + int(9 * math.sin(x / 53.0) + 5 * math.sin(x / 19.0 + 1))
        for y in range(top, 64):
            im.put(x, y, px(138, 176, 168) if y > top else px(112, 150, 146))
    for x in range(W):  # 가까운 산
        top = 36 + int(5 * math.sin(x / 31.0 + 2) + 3 * math.sin(x / 11.0))
        for y in range(top, 64):
            im.put(x, y, px(92, 138, 112) if y > top else px(70, 112, 94))
    return im


# ---------------------------------------------------------------- 궁궐 돌담(위쪽 외벽 띠, 64px 높이, 가로 w)
def palace_wall(w):
    """위에서부터: 기와 지붕(y40~48) / 담 몸(48~56 황토 줄무늬) / 화강암 쌓은 기단(56~64)."""
    im = Img(w, 64)
    for x in range(w):
        # 기와 지붕: 어두운 기와골 + 능선 하이라이트
        for y in range(32, 41):
            c = [px(96, 104, 124), px(80, 88, 108), px(66, 74, 94), px(66, 74, 94), px(56, 62, 80), px(56, 62, 80), px(48, 54, 72), px(48, 54, 72), px(40, 44, 60)][y - 32]
            if y in (34, 35, 37) and x % 4 == 0:
                c = px(100, 108, 126)
            im.put(x, y, c)
        # 처마 끝 막새(둥근 기와 머리)
        im.put(x, 41, px(34, 36, 50))
        im.put(x, 42, px(150, 150, 158) if x % 4 in (1, 2) else px(70, 76, 94))
        im.put(x, 43, px(36, 38, 52) if x % 4 in (1, 2) else px(60, 52, 48))
        # 담 몸: 황토색 + 가로 줄
        for y in range(44, 56):
            c = px(206, 168, 124) if (y - 44) % 6 < 5 else px(176, 138, 100)
            if hsh(x // 2, y) % 17 == 0:
                c = px(190, 152, 110)
            im.put(x, y, c)
        # 기단: 화강암 켜(켜마다 16칸, 어긋나게)
        for y in range(56, 64):
            row = (y - 56) // 4
            off = 8 if row else 0
            c = [px(176, 172, 164), px(158, 154, 148), px(142, 138, 134)][hsh(((x + off) // 16), row) % 3]
            if (y - 56) % 4 == 3 or (x + off) % 16 == 0:
                c = px(104, 100, 100)
            elif (y - 56) % 4 == 0:
                c = px(196, 192, 184)
            im.put(x, y, c)
    return im


def hanok_band(raw):
    """한옥 지붕선 원경 띠(480x64 중 아래쪽): 240폭 원본을 왼쪽엔 그대로, 오른쪽엔 좌우 반전."""
    im = Img(W, 64)
    r = Img.load(raw)
    for k in range(2):
        for y in range(r.h):
            for x in range(r.w):
                c = r.p[y][x]
                if c[3]:
                    im.put((x if k == 0 else (W - 1 - x)), 64 - 48 + y, c)
    return im


# ---------------------------------------------------------------- 바닥 타일(16x16)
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


# ---------------------------------------------------------------- 소품
def korean_pine(v):
    """소나무: 굽은 줄기 + 납작한 솔잎 덩이 3~4단. v=0 큰 것(44x60), v=1 작은 것(36x48)."""
    big = v == 0
    w, h = (44, 60) if big else (36, 48)
    im = Img(w, h)
    cx = w // 2
    trunk = [(cx, h - 1), (cx - 1, h - 8), (cx + 2, h - 16), (cx - 1, h - 24), (cx + 1, h - 32)] if big else \
            [(cx, h - 1), (cx + 1, h - 7), (cx - 1, h - 14), (cx, h - 22), (cx + 1, h - 28)]
    tl = Img(w, h)
    for (x0, y0), (x1, y1) in zip(trunk, trunk[1:]):
        for dx in range(-2, 2):
            line(tl, x0 + dx, y0, x1 + dx, y1, px(112, 72, 46))
    outline_mask(tl, None, px(48, 32, 30))
    for (x, y) in trunk[:2]:  # 밑동은 굵게
        tl.rect(x - 2, y - 1, 5, 2, px(48, 32, 30)); tl.rect(x - 1, y - 1, 3, 1, px(112, 72, 46))
    clumps = [(cx - 10, h - 38, 13, 5), (cx + 9, h - 30, 14, 5), (cx - 2, h - 47, 14, 6), (cx - 11, h - 24, 11, 4)] if big else \
             [(cx - 8, h - 31, 11, 4), (cx + 8, h - 23, 12, 4), (cx - 1, h - 39, 11, 5)]
    gl = Img(w, h)
    for (x0, y0, rx, ry) in clumps:
        for y in range(y0 - ry, y0 + ry + 1):
            for x in range(x0 - rx, x0 + rx + 1):
                if ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2 <= 1.0:
                    t = (y - (y0 - ry)) / (2 * ry)
                    c = px(66, 130, 78) if t < 0.3 else (px(44, 104, 62) if t < 0.7 else px(30, 78, 52))
                    if hsh(x, y) % 7 == 0:
                        c = px(88, 152, 92)
                    gl.put(x, y, c)
    outline_mask(gl, None, px(20, 54, 40))
    im.blit(tl, 0, 0)
    im.blit(gl, 0, 0)
    return im


def stone_bench():
    im = Img(32, 18)
    im.rect(2, 12, 6, 6, OUTLINE); im.rect(3, 12, 4, 5, px(150, 146, 140))
    im.rect(24, 12, 6, 6, OUTLINE); im.rect(25, 12, 4, 5, px(150, 146, 140))
    im.rect(0, 4, 32, 9, OUTLINE)
    im.rect(1, 5, 30, 7, px(184, 180, 172))
    im.rect(1, 5, 30, 2, px(214, 210, 202))
    im.rect(1, 11, 30, 1, px(140, 136, 130))
    for x in (6, 15, 24):
        im.put(x, 8, px(160, 156, 148))
    return im


def planter_bed():
    """소나무 아래 화강암 테두리 화단 52x14: 이끼 낀 흙 + 돌."""
    im = Img(52, 14)
    im.rect(0, 2, 52, 12, OUTLINE)
    im.rect(1, 3, 50, 10, px(150, 142, 128))
    for y in range(4, 11):
        for x in range(2, 50):
            c = px(120, 100, 78) if hsh(x, y) % 5 else px(96, 124, 70)
            im.put(x, y, c)
    im.rect(1, 3, 50, 1, px(206, 202, 192))
    im.rect(1, 12, 50, 1, px(116, 110, 104))
    for x in (9, 30, 41):
        im.rect(x, 6, 4, 3, OUTLINE); im.rect(x + 1, 6, 2, 2, px(170, 166, 158))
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


def crop(im):
    xs = [x for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    ys = [y for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    return im.crop(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


# ---------------------------------------------------------------- 이름판·전광판(슬롯 152,0,176,66 / 362,2,116,36)
def glyphs(s, size, fill, im, cx, cy):
    """Pillow로 글자를 그려 흑백으로 끊은 뒤(안티앨리어싱 제거) Img에 찍는다(목업 전용)."""
    f = ImageFont.truetype(FONT_PATH, size, index=6 if size >= 16 else 0)
    tmp = Image.new("L", (220, 60), 0)
    d = ImageDraw.Draw(tmp)
    box = d.textbbox((0, 0), s, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text((-box[0], -box[1]), s, font=f, fill=255)
    for y in range(th):
        for x in range(tw):
            if tmp.getpixel((x, y)) > 110:
                im.put(cx - tw // 2 + x, cy - th // 2 + y, fill)


def plaque_wood(s, black=False):
    """나무 현판풍: 기와 한 줄 지붕 + 현판(164x48 안, 슬롯 176x66 안). black=True면 먹빛 바탕·금 글씨."""
    im = Img(164, 48)
    for x in range(164):  # 작은 기와 지붕
        for y in range(0, 7):
            c = [px(80, 88, 108), px(66, 74, 94), px(52, 58, 76), px(40, 44, 60), px(34, 36, 50), px(150, 150, 158), px(36, 38, 52)][y]
            if y == 5 and x % 4 not in (1, 2):
                c = px(70, 76, 94)
            im.put(x, y, c)
    for (x, y) in ((0, 0), (163, 0)):
        im.put(x, y, T)
    if black:
        base, frame, ink, nail, hi = px(36, 32, 34), px(214, 170, 60), px(244, 204, 96), px(244, 204, 96), px(54, 48, 50)
    else:
        base, frame, ink, nail, hi = px(168, 116, 70), px(84, 52, 34), px(252, 240, 208), px(226, 190, 90), px(186, 132, 82)
    im.rect(6, 7, 152, 41, OUTLINE)
    im.rect(7, 8, 150, 39, frame)
    im.rect(10, 11, 144, 33, base)
    for y in range(11, 44):  # 나뭇결
        for x in range(10, 154):
            if hsh(x // 9, y, 5) % 11 == 0:
                im.put(x, y, hi if not black else px(44, 40, 42))
    im.rect(10, 11, 144, 1, hi)
    for (x, y) in ((9, 10), (152, 10), (9, 42), (152, 42)):
        im.rect(x, y, 2, 2, nail)
    size = 26 if len(s) <= 3 else 20
    glyphs(s, size, ink, im, 82, 29)
    return im


def plaque_blue(s):
    """현대식 파란 표지판(기존 방식, 비교용): 128x45 면, 기둥 없음(ADR-119)."""
    im = Img(128, 45)
    im.rect(0, 0, 128, 45, OUTLINE)
    im.rect(1, 1, 126, 43, px(255, 255, 255))
    im.rect(3, 3, 122, 39, px(30, 92, 168))
    glyphs(s, 24, px(255, 255, 255), im, 64, 22)
    for (x, y) in ((0, 0), (127, 0), (0, 44), (127, 44)):
        im.put(x, y, T)
    return im


def billboard(wood):
    im = Img(116, 36)
    if wood:
        im.rect(0, 0, 116, 36, OUTLINE); im.rect(1, 1, 114, 34, px(130, 88, 54)); im.rect(1, 1, 114, 1, px(168, 120, 76))
        im.rect(5, 5, 106, 26, px(20, 22, 30))
    else:
        im.box(0, 0, 116, 36, px(30, 34, 44), px(16, 18, 24)); im.rect(3, 3, 110, 30, px(22, 26, 34))
    text(im, "24°C", 10, 9, px(255, 176, 40), 4)
    return im


# ---------------------------------------------------------------- 바닥 격자와 시안 정의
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


def ground_img(grid, tiles):
    im = Img(W, H)
    for r in range(4, 20):
        for c in range(30):
            t = grid[r][c]
            v = hsh(c, r) % 3
            tile = tiles[t][v]
            im.blit(tile, c * 16, r * 16)
            # 길 가장자리: 다른 바닥과 만나는 쪽에 어두운 줄 하나
            for dx, dy, ex, ey, ew, eh in ((0, -1, 0, 0, 16, 1), (0, 1, 0, 15, 16, 1), (-1, 0, 0, 0, 1, 16), (1, 0, 15, 0, 1, 16)):
                nc, nr = c + dx, r + dy
                if t != "S" and 4 <= nr < 20 and 0 <= nc < 30 and grid[nr][nc] != t:
                    im.rect(c * 16 + ex, r * 16 + ey, ew, eh, px(112, 106, 98))
    return im


def build_tiles():
    return {"S": [slab_tile(v) for v in range(3)], "P": [pave_tile(v) for v in range(3)], "G": [gravel_tile(v) for v in range(3)]}


def load_sprites():
    s = {n: crop(Img.load(OUT / f"raw_{n}_try{k}.png")) for n, k in RAW.items() if n != "hanok_row"}
    s["hanok_row_raw"] = OUT / f"raw_{'hanok_row'}_try{RAW['hanok_row']}.png"
    s["pine"], s["pine_s"] = korean_pine(0), korean_pine(1)
    s["bench"], s["bed"], s["jars"] = stone_bench(), planter_bed(), jar_cluster()
    return s


# 시안: 이름·이름판 종류·외벽 구성·바닥·소품 배치(x, y는 스프라이트 왼쪽 위가 아니라 '발 중심 x, 바닥 y')
VARIANTS = {
    "A": dict(title="A 돌담길형", name="광화문", plaque="wood", wall="palace", grid=grid_a, objs=[
        ("haetae_statue", 196, 134), ("haetae_statue", 284, 134),
        ("lantern_post", 164, 178), ("lantern_post", 316, 178), ("lantern_post", 84, 270), ("lantern_post", 428, 270),
        ("bed", 40, 126), ("pine", 40, 122), ("bed", 440, 126), ("pine", 440, 122), ("bed", 40, 306), ("pine_s", 40, 302),
        ("bench", 108, 214), ("bench", 372, 214), ("bench", 150, 296),
    ]),
    "B": dict(title="B 한옥 골목형", name="종로", plaque="blue", wall="hanok", grid=grid_b, objs=[
        ("lantern_post", 20, 140), ("lantern_post", 460, 140), ("lantern_post", 176, 196), ("lantern_post", 304, 196),
        ("lantern_post", 176, 290), ("lantern_post", 304, 290),
        ("jars", 62, 108), ("jars", 420, 108), ("jars", 54, 262), ("jars", 428, 258),
        ("pine_s", 94, 126), ("pine_s", 388, 126),
        ("bench", 124, 220), ("bench", 350, 220),
    ]),
    "C": dict(title="C 혼합형(담+한옥)", name="광화문", plaque="black", wall="mixed", grid=grid_c, objs=[
        ("haetae_statue", 150, 166),
        ("lantern_post", 114, 100), ("lantern_post", 366, 100), ("lantern_post", 176, 232), ("lantern_post", 304, 232),
        ("bed", 36, 160), ("pine", 36, 156), ("bed", 448, 160), ("pine", 448, 156),
        ("pine_s", 76, 288), ("bed", 84, 306),
        ("bench", 100, 216), ("bench", 356, 216),
    ]),
}
LANTERN_HEAD = (15, 10)  # 청사초롱 불빛 위치(크롭된 스프라이트 안 오른쪽 위 근처)
CHARS = [("pixellab_chibi24", 214, 246), ("pixellab_chibi24_female", 252, 250)]


def wall_band(kind, sprites):
    band = sky_band()
    if kind == "palace":
        band.blit(palace_wall(W), 0, 0)
        for gx in (40, 404):
            g = sprites["gate_roof"]
            band.blit(g, gx - g.w // 2, 64 - g.h)
    elif kind == "hanok":
        band.blit(hanok_band(sprites["hanok_row_raw"]), 0, 0)
    else:
        band.blit(palace_wall(W // 2), 0, 0)
        g = sprites["gate_roof"]
        band.blit(g, 56 - g.w // 2, 64 - g.h)
        hb = hanok_band(sprites["hanok_row_raw"]).crop(0, 0, 240, 64)
        band.blit(hb, 240, 0)
    return band


def compose(key, sprites, tiles, chars=False):
    v = VARIANTS[key]
    scene = Img(W, H, (0, 0, 0, 255))
    scene.blit(ground_img(v["grid"](), tiles), 0, 0)
    scene.blit(wall_band(v["wall"], sprites), 0, 0)
    plaque = plaque_wood(v["name"], v["plaque"] == "black") if v["plaque"] != "blue" else plaque_blue(v["name"])
    scene.blit(plaque, 240 - plaque.w // 2, 8 if v["plaque"] != "blue" else 12)
    scene.blit(billboard(v["plaque"] != "blue"), 362, 2)
    draws, objs, lamps = [], [], []
    for n, cx, by in v["objs"]:
        im = sprites[n]
        x, y = cx - im.w // 2, by - im.h
        draws.append((by, len(draws), im, x, y))
        objs.append({"name": n, "x": x, "y": y, "w": im.w, "h": im.h, "depth_y": by})
        if n == "lantern_post":
            lamps.append((x + LANTERN_HEAD[0], y + LANTERN_HEAD[1]))
    if chars:
        for d, cx, by in CHARS:
            c = Img.load(CHIBI / d / "Idle" / "rotations" / "south.png")
            draws.append((by, len(draws), c, cx - 18, by - 30))
    for _, _, im, x, y in sorted(draws, key=lambda t: (t[0], t[1])):
        scene.blit(im, x, y)
    return scene, objs, lamps


# ---------------------------------------------------------------- 밤: 푸른 어둠 + 초롱·담장 조명·한옥 창 불빛
def night(scene, lamps, kind):
    out = Img(W, H, (0, 0, 0, 255))
    for y in range(H):
        for x in range(W):
            r, g, b, _ = scene.p[y][x]
            out.p[y][x] = (int(r * 0.34), int(g * 0.40), int(b * 0.62), 255)
    glows = [(lx, ly, 34, (255, 150, 70), 0.85) for lx, ly in lamps]
    if kind in ("palace", "mixed"):
        span = range(24, W if kind == "palace" else W // 2, 40)
        glows += [(x, 58, 22, (255, 190, 110), 0.7) for x in span]
    if kind in ("hanok", "mixed"):  # 한옥 창 불빛(원본 한옥 지붕선의 창 위치)
        base = 0 if kind == "hanok" else 240
        for wx in (42, 57, 105, 129, 210, 9):
            for xx in ((wx + base), (W - 1 - wx - base) if kind == "hanok" else None):
                if xx is not None:
                    glows.append((xx, 64 - 48 + 31, 11, (255, 206, 120), 0.95))
    for (cx, cy, r, col, a) in glows:
        for y in range(max(0, cy - r), min(H, cy + r + 1)):
            for x in range(max(0, cx - r), min(W, cx + r + 1)):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r:
                    k = a * (1 - d / r) ** 1.6
                    o = out.p[y][x]
                    out.p[y][x] = tuple(min(255, int(o[i] + (col[i] - o[i] * 0.4) * k)) for i in range(3)) + (255,)
    return out


# ---------------------------------------------------------------- 저장 도우미(Pillow는 저장·축소·시트 글자에만)
def to_pil(im):
    p = Image.new("RGB", (im.w, im.h))
    p.putdata([c[:3] for row in im.p for c in row])
    return p


def label(canvas, xy, s, size=18):
    ImageDraw.Draw(canvas).text(xy, s, font=ImageFont.truetype(FONT_PATH, size, index=6), fill=(20, 20, 24))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sprites, tiles = load_sprites(), build_tiles()
    ts = Img(16 * 9, 16)
    for i, t in enumerate(tiles["S"] + tiles["P"] + tiles["G"]):
        ts.blit(t, i * 16, 0)
    to_pil(ts).resize((ts.w * 3, ts.h * 3), Image.NEAREST).save(OUT / "ground_tiles.png")
    names = ["gate_roof", "lantern_post", "haetae_statue", "pine", "pine_s", "bench", "bed", "jars"]
    sh = Image.new("RGBA", (10 + sum(sprites[n].w + 10 for n in names), 80), (214, 208, 196, 255))
    x = 10
    for n in names:
        im = sprites[n]
        rgba = Image.new("RGBA", (im.w, im.h)); rgba.putdata([tuple(c) for row in im.p for c in row])
        sh.alpha_composite(rgba, (x, 8)); x += im.w + 10
    sh.resize((sh.width * 3, sh.height * 3), Image.NEAREST).save(OUT / "sheet_props.png")

    layouts, day, nite, mobile = {}, {}, {}, {}
    for key, v in VARIANTS.items():
        scene, objs, lamps = compose(key, sprites, tiles)
        scene_c, _, _ = compose(key, sprites, tiles, chars=True)
        n = night(scene, lamps, v["wall"])
        day[key], nite[key] = to_pil(scene), to_pil(n)
        for tag, im in (("day", scene), ("night", n)):
            p = to_pil(im)
            p.save(OUT / f"hanok_{key}_{tag}_1x.png")
            p.resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"hanok_{key}_{tag}_2x.png")
        to_pil(scene_c).resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"hanok_{key}_day_chars_2x.png")
        to_pil(night(scene_c, lamps, v["wall"])).resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"hanok_{key}_night_chars_2x.png")
        mobile[key] = day[key].resize((375, 250), Image.BOX)
        g = v["grid"]()
        layouts[key] = {"title": v["title"], "wall": v["wall"], "plaque": v["plaque"], "ground_rows": ["".join(r) for r in g],
                        "ground_legend": {"S": "박석(판석 줄눈)", "P": "가운데 판석 길", "G": "자갈 마당"}, "objects": objs,
                        "slots": {"place_sign": [152, 0, 176, 66], "billboard": [362, 2, 116, 36]}}
    (OUT / "layout.json").write_text(json.dumps({"map": [30, 20], "tile": 16, "variants": layouts}, ensure_ascii=False, indent=1))

    ms = Image.new("RGB", (375, 250 * 3 + 36 * 3), (236, 232, 224))
    for i, key in enumerate("ABC"):
        label(ms, (6, i * 286 + 6), VARIANTS[key]["title"] + " (375px)", 16)
        ms.paste(mobile[key], (0, i * 286 + 32))
    ms.save(OUT / "mobile_375.png")

    for tag, imgs in (("day", day), ("night", nite)):
        sheet = Image.new("RGB", (W * 3 + 16 * 4, H + 64), (236, 232, 224))
        for i, key in enumerate("ABC"):
            label(sheet, (16 + i * (W + 16), 12), VARIANTS[key]["title"] + " — " + {"wood": "나무 현판 이름판", "blue": "파란 표지판(비교용)", "black": "먹빛·금 현판"}[VARIANTS[key]["plaque"]])
            sheet.paste(imgs[key], (16 + i * (W + 16), 48))
        sheet.save(OUT / f"compare_{tag}.png")
    print("ok", OUT)


if __name__ == "__main__":
    main()

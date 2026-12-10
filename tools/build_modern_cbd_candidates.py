#!/usr/bin/env python3
"""T66: modern_cbd(세련된 도심 오피스 지구) 후보 시안 — 코드로 그리는 것(하늘·유리 커튼월·박스형 건물·화강석 바닥·데크·화단·공공자전거·키오스크·조형물)과
PixelLab 2장(외벽 대표 1장×2안, 추상 조형물 1장)을 합쳐 30x20 목업(낮·밤, 1x·2x)과 비교 시트·375px 휴대폰 축소본을 만든다.
게임 에셋·게임 코드는 건드리지 않는다(후보 폴더만). 결정적 출력.

실행: python3 tools/build_modern_cbd_candidates.py
입력: tools/third_party/pixellab_modern_cbd/candidates/raw_*_try*.png (build_modern_cbd_pixellab.py가 만듦),
      tools/third_party/pixellab_city/ (T63 쇠 벤치 bench_metal·가로등·자전거 거치대·쓰레기통·가로수·택시·셔틀 정류장),
      client/public/assets/characters/ (크기감용 캐릭터 프레임)
출력: tools/third_party/pixellab_modern_cbd/candidates/ 의
      modern_cbd_{a,b,c}_{day,night}_{1x,2x}.png, compare_day.png, compare_night.png, mobile_375.png, layout_{a,b,c}.json
(비교 시트·휴대폰 축소본의 글자와 축소는 Pillow가 있으면 쓴다. 없으면 글자 없이 만든다.)

안: A 판교형(낮은 유리 사옥+넓은 목재 데크) / B 강남·여의도형(초고층+위쪽 차도) / C 가산·구로형(지식산업센터 박스형+셔틀 정류장).
규격: 30x20칸·16px, 위쪽 외벽 띠 y0~79(5행), 이름판 슬롯(152,0,176,66)·전광판 슬롯(362,2,116x36), 바닥은 y80부터. 실외(날씨 연출).
실제 회사·건물명·로고·간판 없음(이름판·전광판은 자리 표시).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import (  # noqa: E402  (코드 그리기 도우미·글자·나무·생울타리 재사용)
    FONT, GRASS_DK, OUTLINE, T, Img, grass_px, hsh, leafy_tree, line, outline_mask, ring, text,
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_modern_cbd" / "candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
CHARS = ROOT / "client" / "public" / "assets" / "characters"
W, H, GROUND = 480, 320, 80

FONT.update({"P": "111101111100100", "Y": "101101010010010", "O": "111101101101111", "S": "111100111001111", "-": "000000111000000"})
RAW = {"facade_b_l": 1, "facade_a_l": 1, "prop_sculpture": 1}  # 사용할 PixelLab 시도 번호


def load_city(name):
    return Img.load(CITY / f"{name}.png")


def raw(name):
    return Img.load(OUT / f"raw_{name}_try{RAW[name]}.png")


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


# ---------------------------------------------------------------- 하늘(낮·밤)
def sky(night):
    im = Img(W, GROUND)
    top, hor = ((18, 26, 58), (58, 70, 112)) if night else ((132, 184, 228), (214, 232, 246))
    for y in range(GROUND):
        c = mix(top, hor, y / (GROUND - 1))
        for x in range(W):
            im.put(x, y, c)
    if night:
        for x in range(W):
            for y in range(GROUND - 20):
                if hsh(x, y, 9) % 420 == 0:
                    im.put(x, y, (226, 230, 255, 255))
    else:
        for (cx, cy, w) in ((50, 12, 30), (200, 6, 22), (330, 20, 28), (440, 10, 24)):
            for dx in range(-w // 2, w // 2):
                hgt = max(1, int(4 * (1 - (abs(dx) / (w / 2)) ** 2) + (hsh(dx, cx) % 2)))
                for dy in range(hgt):
                    im.put(cx + dx, cy + dy, (248, 251, 254, 255) if dy < hgt - 1 else (228, 240, 250, 255))
    return im


def far_haze(im, night, seed, hmin=22, hmax=44):
    """아주 먼 도심 실루엣(건물 사이 틈에서만 보임)."""
    base = (44, 54, 92, 255) if night else (168, 196, 220, 255)
    x = 0
    while x < W:
        w = 10 + hsh(x, seed) % 14
        h = hmin + hsh(x, seed + 1) % (hmax - hmin)
        im.rect(x, GROUND - h, w, h, base)
        x += w + hsh(x, seed + 2) % 4
    return im


# ---------------------------------------------------------------- 건물 그리기(코드)
GLASS_SETS = {
    "blue": [(70, 138, 214, 255), (88, 156, 228, 255), (110, 176, 238, 255), (58, 120, 196, 255)],
    "steel": [(52, 96, 154, 255), (64, 112, 172, 255), (80, 130, 188, 255), (44, 84, 138, 255)],
    "teal": [(70, 160, 172, 255), (88, 178, 188, 255), (110, 196, 204, 255), (60, 144, 158, 255)],
    "sky": [(112, 176, 226, 255), (134, 192, 236, 255), (160, 208, 242, 255), (96, 160, 212, 255)],
}
MULLION = (34, 54, 88, 255)
STONE, STONE_DK, STONE_LT = (178, 172, 162, 255), (126, 120, 112, 255), (214, 208, 196, 255)


def curtain_tower(w, h, glass, col=6, fl=7, podium=14, crown=0, streaks=((0.18, 5),)):
    """유리 커튼월 탑 w x h: 1px 어두운 멀리언 격자(g<90) + 아래로 갈수록 어두운 4단 유리 + 대각 하늘 반사 + 아래 석재 포디움 + 옥상 기계실."""
    im = Img(w, h + crown)
    ox = crown
    pal = GLASS_SETS[glass]
    im.rect(0, ox, w, h, OUTLINE)
    for y in range(ox + 1, ox + h - podium):
        for x in range(1, w - 1):
            gy = (y - ox) // fl
            if (x - 1) % col == 0 or (y - ox - 1) % fl == 0:
                im.put(x, y, MULLION)
                continue
            k = min(3, 1 + (hsh(x // col, gy, w) % 3) - (1 if (y - ox) > h * 0.65 else 0))
            im.put(x, y, pal[max(0, k)])
    for (frac, wd) in streaks:  # 대각 반사 줄
        for y in range(ox + 2, ox + h - podium - 2):
            sx = int(w * frac + (y - ox) * 0.55)
            for dx in range(wd):
                x = sx + dx
                if 1 < x < w - 2 and (x - 1) % col != 0 and (y - ox - 1) % fl != 0:
                    im.put(x, y, mix(im.p[y][x], (236, 246, 255, 255), 0.55))
    if podium:  # 포디움: 석재 + 로비 유리문 2~3개
        py = ox + h - podium
        im.rect(0, py, w, podium, OUTLINE)
        im.rect(1, py + 1, w - 2, podium - 2, STONE)
        im.rect(1, py + 1, w - 2, 1, STONE_LT)
        for i in range(max(1, (w - 8) // 30)):
            dx = 6 + i * 30 if w > 40 else 6
            im.rect(dx, py + 4, 18, podium - 4, OUTLINE)
            im.rect(dx + 1, py + 5, 16, podium - 5, (40, 72, 112, 255))
            im.rect(dx + 8, py + 5, 1, podium - 5, OUTLINE)
    if crown:  # 옥상 기계실 + 안테나
        im.rect(w // 2 - 12, ox - 5, 24, 5, OUTLINE)
        im.rect(w // 2 - 11, ox - 4, 22, 4, (150, 160, 176, 255))
        im.rect(w // 2, 0, 1, ox - 4, (70, 76, 90, 255))
        im.put(w // 2, 0, (230, 60, 60, 255))
    return im


def panel_block(w, h, wall, accent_rows=(3,), stairs=False, dock=True):
    """지식산업센터 박스형: 프리캐스트 패널 벽 + 작은 사각 띠창(8x8 격자) + 파란 포인트 띠 + (옵션)옆 계단탑 + 1층 화물 셔터 + 옥상 실외기."""
    im = Img(w, h)
    im.rect(0, 0, w, h, OUTLINE)
    im.rect(1, 1, w - 2, h - 2, wall)
    for y in range(2, h - 10):
        for x in range(1, w - 1):
            if (y % 8 == 0):
                im.put(x, y, mul(wall, 0.9))
            if (x + 4) % 24 == 0:
                im.put(x, y, mul(wall, 0.92))
    fl = 0
    for y in range(6, h - 12, 8):  # 층마다 띠창 2px 사이 간격
        for x in range(5, w - 5, 8):
            if stairs and x > w - 30:
                continue
            im.rect(x, y, 6, 5, (28, 46, 76, 255))
            im.rect(x + 1, y + 1, 4, 3, (112, 156, 200, 255))
            im.put(x + 1, y + 1, (170, 204, 232, 255))
        fl += 1
    for r in accent_rows:
        y = 6 + r * 8 - 2
        if y + 2 < h - 12:
            im.rect(1, y, w - 2, 2, (46, 116, 196, 255))
    if stairs:  # 계단탑: 대각 계단 창
        sx = w - 28
        im.rect(sx, 1, 27, h - 2, mul(wall, 0.84))
        im.rect(sx, 1, 1, h - 2, OUTLINE)
        for y in range(4, h - 14, 9):
            for i in range(10):
                im.rect(sx + 5 + i * 2, y + 7 - i * 0 - (i // 2), 2, 2, (110, 150, 190, 255))
            im.rect(sx + 4, y, 19, 1, OUTLINE)
    # 1층: 화물 셔터 + 현관 캐노피
    gy = h - 12
    im.rect(1, gy, w - 2, 11, mul(wall, 0.8))
    im.rect(1, gy, w - 2, 1, OUTLINE)
    if dock:
        for x in range(8, w - 30, 34):
            im.rect(x, gy + 3, 22, 8, OUTLINE)
            im.rect(x + 1, gy + 4, 20, 7, (96, 104, 116, 255))
            for sy in range(gy + 5, gy + 11, 2):
                im.rect(x + 1, sy, 20, 1, (122, 130, 142, 255))
            im.rect(x, gy + 2, 22, 1, (240, 200, 60, 255))
    ex = w // 2 - 14 if w < 130 else w - 70
    im.rect(ex, gy + 2, 28, 3, (46, 116, 196, 255))
    im.rect(ex + 3, gy + 5, 22, 6, OUTLINE)
    im.rect(ex + 4, gy + 6, 20, 5, (120, 170, 214, 255))
    for x in range(6, w - 8, 12):  # 옥상 실외기
        if hsh(x, w) % 2:
            im.rect(x, 0, 8, 1, OUTLINE)
    return im


def low_glass(w, h, glass="teal", terrace=True):
    """낮은 유리 사옥(판교형 옆 건물): 가로 층띠 + 옥상 정원."""
    im = Img(w, h)
    im.rect(0, 0, w, h, OUTLINE)
    pal = GLASS_SETS[glass]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            band = (y - 1) % 12
            if band >= 10:
                im.put(x, y, (232, 236, 238, 255) if band == 10 else (178, 184, 188, 255))
            elif (x - 1) % 9 == 0:
                im.put(x, y, MULLION)
            else:
                im.put(x, y, pal[(hsh(x // 9, (y - 1) // 12) % 3) + (0 if y < h * 0.6 else 0)])
    im.rect(1, h - 12, w - 2, 11, (214, 218, 220, 255))
    for i in range(w // 26):
        dx = 6 + i * 26
        im.rect(dx, h - 9, 16, 8, OUTLINE)
        im.rect(dx + 1, h - 8, 14, 7, (54, 100, 120, 255))
    if terrace:  # 옥상 정원
        for x in range(2, w - 8, 9):
            im.rect(x, -1, 9, 0, T)
    return im


def shrubs(im, y, x0, x1, step=11):
    for x in range(x0, x1, step):
        r = 3 + hsh(x, y) % 2
        for dy in range(-r, 1):
            for dx in range(-r - 2, r + 3):
                if dx * dx / ((r + 2) ** 2) + dy * dy / (r * r) <= 1:
                    im.put(x + dx, y + dy, (62, 134, 70, 255) if dy < -1 else (44, 104, 58, 255))
        im.put(x - 1, y - r, (112, 186, 96, 255))


def find_windows(im, cw, ch, frac=0.8, x0=0, y0=0):
    """PixelLab 그림 위에서 유리 칸(파랑·청록 밝은 색)이 frac 이상인 cw x ch 격자 칸 목록(밤에 불 켤 후보)."""
    out = []
    for gy in range(y0, im.h - ch, ch):
        for gx in range(x0, im.w - cw, cw):
            n = 0
            for yy in range(gy, gy + ch):
                for xx in range(gx, gx + cw):
                    c = im.p[yy][xx]
                    if c[3] == 255 and c[2] > c[0] + 30 and c[1] > 100:
                        n += 1
            if n >= cw * ch * frac:
                out.append((gx, gy, cw, ch))
    return out


def cell_windows(w, h, cw, ch, ox, oy, y_stop):
    return [(ox + 1 + x, oy + 1 + y, cw, ch) for y in range(0, y_stop - 2, ch + 1) for x in range(0, w - 4, cw + 1)]


# ---------------------------------------------------------------- 외벽 띠 3안 (480x80, 불 켤 창 목록 windows 포함)
def facade_a(night):
    im = sky(night)
    far_haze(im, night, 31, 18, 34)
    wins = []

    def put(img, x, y, glass_wins=None):
        im.blit(img, x, y)
        for (gx, gy, cw, ch) in (glass_wins or []):
            wins.append((x + gx, y + gy, cw, ch))
    pl = raw("facade_a_l")
    lft = low_glass(132, 40, "teal")
    rgt = low_glass(150, 32, "sky")
    put(lft, 0, GROUND - 2 - 40, [(2 + i * 9, 3 + j * 12, 7, 6) for i in range(14) for j in range(3)])
    put(rgt, 330, GROUND - 2 - 32, [(2 + i * 9, 3 + j * 12, 7, 6) for i in range(16) for j in range(2)])
    shrubs(im, GROUND - 3, 4, 128, 12)
    shrubs(im, GROUND - 3, 338, 476, 12)
    put(pl, 120, 0, find_windows(pl, 6, 5, 0.85, 20))
    im.rect(0, GROUND - 2, W, 2, (96, 98, 104, 255))
    im.rect(0, GROUND - 2, W, 1, (188, 190, 194, 255))
    return im, wins, 0.55


def facade_b(night):
    im = sky(night)
    far_haze(im, night, 47, 30, 60)
    wins = []

    def tower(img, x, y):
        im.blit(img, x, y)
        gh = img.h
        podium = 14
        for yy in range(1 + (img.h - gh), img.h - podium - 2, 8):
            for xx in range(2, img.w - 4, 7):
                wins.append((x + xx, y + yy + 1, 5, 6))
    t1 = curtain_tower(92, 62, "steel", crown=7, streaks=((0.25, 4),))
    t3 = curtain_tower(78, 52, "sky", crown=6, streaks=((0.5, 5), (0.15, 2)))
    t4 = curtain_tower(116, 80, "steel", col=7, fl=8, streaks=((0.3, 6),))
    tower(t1, 152, GROUND - 2 - t1.h + 2)
    tower(t3, 296, GROUND - 2 - t3.h + 2)
    tower(t4, 376, GROUND - 2 - t4.h + 2)
    pl = raw("facade_b_l")  # 대표 초고층(PixelLab)은 이름판에 안 가리게 왼쪽에 둔다
    im.blit(pl, -14, 0)
    wins += [(-14 + gx, gy, cw, ch) for (gx, gy, cw, ch) in find_windows(pl, 6, 6, 0.8, 24)]
    im.rect(0, GROUND - 2, W, 2, (96, 98, 104, 255))
    im.rect(0, GROUND - 2, W, 1, (188, 190, 194, 255))
    return im, wins, 0.62


def facade_c(night):
    im = sky(night)
    far_haze(im, night, 59, 24, 48)
    wins = []
    wall1, wall2, wall3 = (206, 202, 194, 255), (186, 190, 192, 255), (214, 204, 186, 255)
    specs = [(0, 124, 70, wall1, (4,), True), (116, 150, 78, wall2, (2, 6), False), (258, 112, 66, wall3, (5,), True), (364, 116, 72, wall2, (3,), False)]
    for (x, w, h, wall, acc, stairs) in specs:
        b = panel_block(w, h, wall, acc, stairs)
        y = GROUND - 2 - h
        im.blit(b, x, y)
        for yy in range(6, h - 12, 8):
            for xx in range(5, w - 5, 8):
                if stairs and xx > w - 30:
                    continue
                wins.append((x + xx + 1, y + yy + 1, 4, 3))
    im.rect(0, GROUND - 2, W, 2, (96, 98, 104, 255))
    im.rect(0, GROUND - 2, W, 1, (188, 190, 194, 255))
    return im, wins, 0.5


# ---------------------------------------------------------------- 바닥
def granite(im, x0, y0, x1, y1):
    for y in range(y0, y1):
        row = y // 16
        for x in range(x0, x1):
            xo = x + (16 if row % 2 else 0)
            slab = hsh(xo // 32, row)
            c = [(190, 188, 184), (184, 182, 178), (196, 194, 190)][slab % 3]
            h = hsh(x, y, 3) % 53
            if h == 0:
                c = (150, 148, 146)
            elif h in (1, 2):
                c = (208, 206, 202)
            if y % 16 == 15 or xo % 32 == 31:
                c = (158, 156, 154)
            elif y % 16 == 0 or xo % 32 == 0:
                c = (206, 204, 200)
            im.put(x, y, c + (255,))


def deck(im, x0, y0, x1, y1):
    for y in range(y0, y1):
        row = (y - y0) // 4
        for x in range(x0, x1):
            xo = x + hsh(row, 1) % 40
            c = [(176, 128, 86), (166, 118, 80), (186, 138, 94)][hsh(xo // 48, row) % 3]
            if (y - y0) % 4 == 3:
                c = (112, 76, 54)
            elif xo % 48 == 47:
                c = (112, 76, 54)
            elif hsh(x, y, 4) % 61 == 0:
                c = (150, 104, 70)
            im.put(x, y, c + (255,))
    im.rect(x0, y0, x1 - x0, 1, (214, 190, 150, 255))
    im.rect(x0, y1 - 1, x1 - x0, 1, (96, 66, 48, 255))
    im.rect(x0, y0, 1, y1 - y0, (96, 66, 48, 255))
    im.rect(x1 - 1, y0, 1, y1 - y0, (96, 66, 48, 255))


def asphalt(im, y0, y1):
    for y in range(y0, y1):
        for x in range(W):
            c = (76, 78, 86) if hsh(x // 3, y // 3) % 7 else (70, 72, 80)
            if hsh(x, y, 8) % 40 == 0:
                c = (96, 98, 104)
            im.put(x, y, c + (255,))
    mid = (y0 + y1) // 2
    for x in range(0, W, 40):
        im.rect(x + 8, mid, 22, 2, (232, 200, 72, 255))
    im.rect(0, y1 - 3, W, 1, (210, 206, 198, 255))
    im.rect(0, y1 - 2, W, 2, (150, 146, 140, 255))
    im.rect(0, y0, W, 1, (60, 62, 70, 255))


def accent_stripe(im, y, color=(70, 132, 200, 255)):
    im.rect(0, y, W, 2, color)
    im.rect(0, y + 2, W, 1, (150, 148, 146, 255))


def planter(w, h, kind=0):
    """화강석 테두리 화단 w x h: 위는 잔디(화단 면), 아래 앞면은 석재 측면."""
    im = Img(w, h)
    side = 6
    im.rect(0, 0, w, h, OUTLINE)
    im.rect(1, 1, w - 2, h - 2, STONE_LT)
    im.rect(1, h - side - 1, w - 2, side, STONE)
    im.rect(1, h - 2, w - 2, 1, STONE_DK)
    for y in range(3, h - side - 2):
        for x in range(3, w - 3):
            im.put(x, y, grass_px(x, y, kind))
    for x in range(5, w - 5, 7):
        yy = 4 + hsh(x, kind, w) % max(1, h - side - 9)
        if yy < h - side - 4:
            c = [(244, 130, 168, 255), (252, 222, 100, 255), (255, 255, 255, 255)][hsh(x, kind) % 3]
            im.put(x, yy, c); im.put(x + 1, yy, c); im.put(x, yy + 1, (60, 124, 66, 255))
    return im


def public_bikes():
    """공공자전거 거치대 + 3대(민트 프레임, 로고 없음) 48x20."""
    im = Img(48, 20)
    mint, dk = (112, 206, 178, 255), (52, 120, 108, 255)
    for i in range(3):
        ox = 3 + i * 15
        ring(im, ox + 3, 14, 3, OUTLINE); ring(im, ox + 11, 14, 3, OUTLINE)
        line(im, ox + 3, 14, ox + 7, 8, mint); line(im, ox + 7, 8, ox + 11, 14, mint); line(im, ox + 3, 14, ox + 7, 14, mint)
        line(im, ox + 7, 8, ox + 7, 14, dk); line(im, ox + 10, 7, ox + 11, 14, dk); line(im, ox + 9, 6, ox + 12, 6, OUTLINE)
        line(im, ox + 5, 7, ox + 8, 7, OUTLINE)
        im.rect(ox + 6, 10, 3, 2, (230, 244, 238, 255))  # 앞 바구니 대신 가방 거치
    im.rect(0, 17, 48, 3, OUTLINE)
    im.rect(1, 18, 46, 1, (140, 146, 156, 255))
    for x in (2, 15, 30, 44):
        im.rect(x, 12, 2, 6, (110, 116, 126, 255))
    return im


def kiosk():
    """도심 안내 키오스크 부스 20x34: 회색 본체 + 파란 유리창 + 화면 + 차양."""
    im = Img(20, 34)
    im.rect(1, 6, 18, 28, OUTLINE)
    im.rect(2, 7, 16, 26, (170, 176, 186, 255))
    im.rect(2, 7, 1, 26, (206, 212, 220, 255))
    im.rect(4, 12, 12, 9, OUTLINE)
    im.rect(5, 13, 10, 7, (96, 168, 216, 255))
    im.rect(5, 13, 10, 2, (160, 210, 238, 255))
    im.rect(5, 23, 10, 5, OUTLINE)
    im.rect(6, 24, 8, 3, (36, 44, 58, 255))
    im.rect(7, 25, 6, 1, (255, 190, 70, 255))
    im.rect(0, 3, 20, 4, OUTLINE)
    im.rect(1, 4, 18, 2, (240, 150, 60, 255))
    im.rect(2, 1, 16, 2, OUTLINE)
    im.rect(3, 2, 14, 1, (230, 232, 236, 255))
    im.rect(1, 31, 18, 3, OUTLINE)
    return im


def cube_art():
    """C안용 추상 조형물: 어긋나게 쌓은 큐브 3개(스테인리스·청색 유리) 32x40."""
    im = Img(32, 40)
    im.rect(2, 36, 28, 4, OUTLINE); im.rect(3, 37, 26, 2, STONE)
    for (x, y, s, c) in ((4, 18, 18, (176, 186, 198, 255)), (13, 6, 15, (96, 150, 206, 255)), (7, 24, 14, (214, 220, 228, 255))):
        im.rect(x, y, s, s, OUTLINE)
        im.rect(x + 1, y + 1, s - 2, s - 2, c)
        im.rect(x + 1, y + 1, s - 2, 2, mul(c, 1.18))
        im.rect(x + s - 3, y + 1, 2, s - 2, mul(c, 0.82))
    return im


def sign_panel():
    """이름판 자리 표시(128x45, 임시 영문; 실제는 갈무리 한글)."""
    im = Img(128, 45)
    im.rect(0, 0, 128, 45, OUTLINE)
    im.rect(1, 1, 126, 43, (240, 242, 246, 255))
    im.rect(3, 3, 122, 39, (28, 44, 74, 255))
    return im


def billboard():
    im = Img(116, 36)
    im.box(0, 0, 116, 36, (30, 34, 44, 255), (16, 18, 24, 255))
    im.rect(3, 3, 110, 30, (22, 26, 34, 255))
    text(im, "24°C", 10, 9, (255, 176, 40, 255), 4)
    return im


def char_frame(name, col=0, row=0):
    return Img.load(CHARS / name).crop(col * 16, row * 32, 16, 32)


# ---------------------------------------------------------------- 밤 처리
def night_tint(im):
    out = Img(im.w, im.h)
    for y in range(im.h):
        for x in range(im.w):
            c = im.p[y][x]
            if c[3] == 0:
                continue
            out.p[y][x] = (int(c[0] * 0.40), int(c[1] * 0.47), int(c[2] * 0.70), c[3])
    return out


def light_windows(im, wins, density, seed):
    warm = [(255, 214, 122, 255), (255, 200, 100, 255), (255, 228, 160, 255), (214, 232, 255, 255)]
    for (x, y, w, h) in wins:
        k = hsh(x // 6, y // 6, seed)
        if (k % 100) < density * 100:
            c = warm[(k >> 8) % 3 if (k >> 8) % 11 else 3]
            im.rect(x, y, w - 1, h - 1, c)
            im.rect(x, y, w - 1, 1, mix(c, (255, 255, 255, 255), 0.4))


def glow(im, cx, cy, r, color, strength):
    for y in range(max(0, cy - r), min(im.h, cy + r + 1)):
        for x in range(max(0, cx - r), min(im.w, cx + r + 1)):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= r:
                t = (1 - d / r) ** 2 * strength
                c = im.p[y][x]
                im.p[y][x] = tuple(min(255, int(c[i] + color[i] * t)) for i in range(3)) + (255,)


# ---------------------------------------------------------------- 안별 배치
def scene(variant, night):
    fac_fn = {"a": facade_a, "b": facade_b, "c": facade_c}[variant]
    fac, wins, dens = fac_fn(night)
    base = Img(W, H)
    granite(base, 0, GROUND, W, H)
    objs = []  # 레이아웃 기록
    draws = []

    def place(kind, img, x, y, note="", block=True, flat=False, lamp=None):
        d = y if flat else y + img.h
        objs.append({"name": kind, "x": x, "y": y, "w": img.w, "h": img.h, "depth_y": d, "blocks": block and not flat, "note": note})
        draws.append((d, len(draws), img, x, y))
        if lamp:
            lamps.append((x + lamp[0], y + lamp[1]))
    lamps = []
    lamp_img, bench, bikerack, trash = load_city("streetlight"), load_city("bench_metal"), load_city("bike_rack"), load_city("trash_bin")
    tree_s = load_city("street_tree")
    pb, ki, sculpt = public_bikes(), kiosk(), raw("prop_sculpture")

    if variant == "a":  # 판교형: 목재 데크 + 낮은 유리 사옥
        deck(base, 48, 128, 432, 272)
        base.rect(48, 272, 384, 2, (120, 120, 118, 255))
        for (x, y, w, h, k) in ((8, 96, 88, 30, 0), (384, 96, 88, 30, 1), (8, 188, 40, 70, 2), (432, 188, 40, 70, 0)):
            place("planter", planter(w, h, k), x, y, "잔디 화단(화강석 테두리)")
        place("tree", leafy_tree(0), 16, 62, "활엽수(화단 위, 위쪽 틀)")
        place("tree", leafy_tree(1), 416, 62, "활엽수(화단 위, 위쪽 틀)")
        place("sculpture", sculpt, 96, 140, "추상 조형물(PixelLab, 스테인리스 고리)")
        place("kiosk", ki, 356, 136, "안내 키오스크")
        for (x, y) in ((132, 232), (260, 232), (356, 212)):
            place("bench_metal", bench, x, y, "금속 벤치(T63 재사용)")
        place("bikes", pb, 392, 150, "공공자전거 거치대(로고 없음)")
        place("trash", trash, 340, 250, "쓰레기통")
        for (x, y) in ((140, 100), (340, 100), (28, 280), (440, 280)):
            place("streetlight", lamp_img, x, y, "가로등", lamp=(8, 4))
        chars = [("f_0.png", 218, 252), ("m_3.png", 244, 262)]
    elif variant == "b":  # 강남·여의도형: 위쪽 차도 + 초고층
        asphalt(base, GROUND, 112)
        accent_stripe(base, 224, (190, 192, 196, 255))
        for (x, y, w, h, k) in ((56, 140, 72, 34, 0), (352, 140, 72, 34, 1)):
            place("planter", planter(w, h, k), x, y, "정사각 화단")
        place("tree", tree_s, 76, 116, "가로수")
        place("tree", tree_s, 372, 116, "가로수")
        place("sculpture", sculpt, 216, 148, "추상 조형물(PixelLab, 스테인리스 고리)")
        place("taxi", load_city("taxi_side"), 80, 84, "택시(위쪽 차도 · 정지 목업)", flat=True)
        place("bus", load_city("bus_red2"), 280, 70, "버스(위쪽 차도 · 정지 목업)", flat=True)
        for (x, y) in ((120, 236), (296, 236)):
            place("bench_metal", bench, x, y, "금속 벤치(T63 재사용)")
        place("kiosk", ki, 36, 236, "안내 키오스크")
        place("bikes", pb, 400, 240, "공공자전거 거치대(로고 없음)")
        place("trash", trash, 340, 268, "쓰레기통")
        for (x, y) in ((24, 130), (444, 130), (200, 286), (264, 286)):
            place("streetlight", lamp_img, x, y, "가로등", lamp=(8, 4))
        chars = [("m_1.png", 198, 214), ("f_4.png", 226, 220)]
    else:  # 가산·구로형: 파란 포인트 띠 포장 + 셔틀 정류장
        accent_stripe(base, 128, (70, 132, 200, 255))
        accent_stripe(base, 256, (70, 132, 200, 255))
        for (x, y, w, h, k) in ((96, 92, 128, 24, 0), (256, 92, 128, 24, 1)):
            place("planter", planter(w, h, k), x, y, "긴 잔디 화단")
        place("shuttle_stop", load_city("bus_stop_wide"), 20, 100, "셔틀 정류장(기존 버스 정류장 재사용)")
        place("cube_art", cube_art(), 216, 150, "추상 조형물(코드, 큐브)")
        for (x, y) in ((420, 96), (16, 168)):
            place("tree", tree_s, x, y, "가로수")
        for (x, y) in ((104, 228), (300, 228)):
            place("bench_metal", bench, x, y, "금속 벤치(T63 재사용)")
        place("bikes", pb, 392, 160, "공공자전거 거치대(로고 없음)")
        place("kiosk", ki, 440, 232, "안내 키오스크")
        place("trash", trash, 200, 268, "쓰레기통")
        for (x, y) in ((160, 140), (330, 140), (24, 284), (440, 284)):
            place("streetlight", lamp_img, x, y, "가로등", lamp=(8, 4))
        chars = [("f_6.png", 222, 214), ("m_5.png", 252, 222)]

    # --- 합성
    if night:
        base = night_tint(base)
        fac_t = night_tint(fac)
        light_windows(fac_t, wins, dens, 7)
        fac = fac_t
    scene_im = Img(W, H, (0, 0, 0, 255))
    scene_im.blit(base, 0, 0)
    scene_im.blit(fac, 0, 0)
    items = [(d, i, img, x, y) for (d, i, img, x, y) in draws]
    for (cf, cx, cy) in chars:  # 캐릭터도 같은 깊이 정렬에 넣는다(발 y = cy + 32)
        items.append((cy + 32, len(items), char_frame(cf), cx, cy))
    for _, _, img, x, y in sorted(items, key=lambda t: (t[0], t[1])):
        scene_im.blit(night_tint(img) if night else img, x, y)
    # 이름판(슬롯 152,0,176,66의 가운데·위) + 전광판
    sg = sign_panel()
    text(sg, {"a": "PANGYO", "b": "GANGNAM", "c": "GASAN"}[variant], 64 - (len({"a": "PANGYO", "b": "GANGNAM", "c": "GASAN"}[variant]) * 4 * 2 - 2) // 2, 14, (255, 255, 255, 255), 2)
    scene_im.blit(night_tint(sg) if night else sg, 176, 12)
    scene_im.blit(billboard(), 362, 2)
    if night:
        for (lx, ly) in lamps:
            glow(scene_im, lx, ly, 22, (255, 196, 110), 0.55)
        for (lx, ly) in lamps:
            scene_im.rect(lx - 1, ly - 1, 3, 2, (255, 236, 170, 255))
        glow(scene_im, 240, 70, 60, (120, 150, 255), 0.10)
    objs.append({"name": "place_sign", "x": 152, "y": 0, "w": 176, "h": 66, "note": "이름판 슬롯(ADR-119, 판은 슬롯 안쪽 가운데)"})
    objs.append({"name": "billboard", "x": 362, "y": 2, "w": 116, "h": 36, "note": "전광판 슬롯(ADR-130)"})
    return scene_im, objs, wins


# ---------------------------------------------------------------- 시트·축소본(Pillow 선택)
def to_pil(im):
    from PIL import Image
    return Image.frombytes("RGBA", (im.w, im.h), bytes(v for row in im.p for c in row for v in c))


def font(size):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/AppleSDGothicNeo.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def sheets(shots):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Pillow 없음: 비교 시트·휴대폰 축소본을 건너뜀")
        return
    names = {"a": "A 판교형 - 낮은 유리 사옥 + 넓은 목재 데크", "b": "B 강남·여의도형 - 초고층 + 위쪽 차도 + 화강석 광장",
             "c": "C 가산·구로형 - 지식산업센터 박스형 + 셔틀 정류장"}
    for tod in ("day", "night"):
        sheet = Image.new("RGB", (960 + 40, 3 * (640 + 56) + 16), (28, 30, 38))
        d = ImageDraw.Draw(sheet)
        for i, v in enumerate("abc"):
            y = 16 + i * (640 + 56)
            d.text((20, y + 4), names[v] + ("  (밤)" if tod == "night" else "  (낮)"), font=font(30), fill=(240, 240, 244))
            sheet.paste(to_pil(shots[(v, tod)]).resize((960, 640), Image.NEAREST).convert("RGB"), (20, y + 44))
        sheet.save(OUT / f"compare_{tod}.png")
    # 375px 휴대폰 폭: 480 -> 375 (0.78배, 부드러운 축소). 3안 낮 + 3안 밤을 세로로 한 장
    ph = Image.new("RGB", (2 * 375 + 36, 3 * 250 + 4 * 14 + 28), (60, 62, 70))
    d = ImageDraw.Draw(ph)
    for i, v in enumerate("abc"):
        for j, tod in enumerate(("day", "night")):
            ph.paste(to_pil(shots[(v, tod)]).resize((375, 250), Image.LANCZOS).convert("RGB"), (12 + j * 387, 28 + i * 264))
    d.text((12, 4), "375px 폭 축소(0.78배)  왼쪽 낮 / 오른쪽 밤,  위부터 A 판교형 · B 강남형 · C 가산형", font=font(15), fill=(235, 235, 240))
    ph.save(OUT / "mobile_375.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = {}
    for v in "abc":
        for tod in ("day", "night"):
            im, objs, wins = scene(v, tod == "night")
            shots[(v, tod)] = im
            im.save(OUT / f"modern_cbd_{v}_{tod}_1x.png")
            im.scaled(2).save(OUT / f"modern_cbd_{v}_{tod}_2x.png")
            if tod == "day":
                (OUT / f"layout_{v}.json").write_text(json.dumps(
                    {"map": [30, 20], "tile": 16, "facade_band": [0, 0, 480, 80], "ground_y": GROUND, "night_windows": len(wins), "objects": objs},
                    ensure_ascii=False, indent=1))
    sheets(shots)


if __name__ == "__main__":
    main()

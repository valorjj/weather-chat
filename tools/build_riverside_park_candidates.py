#!/usr/bin/env python3
"""R13: riverside_park(하천·공원 산책로) 후보 조립 — 코드로 그리는 것(하늘·능선·다리·물 타일·잔디↔흙길 타일셋·자전거길·나무·화단·억새 등)과
PixelLab 원경 2장·운동기구 2·정자 1을 합쳐 30x20 목업(3배 확대 1440x960)과 확인 시트를 만든다. 표준 라이브러리만, 결정적 출력.
게임 에셋 폴더·R11 후보 폴더는 건드리지 않는다.

실행: python3 tools/build_riverside_park_candidates.py
입력: tools/third_party/riverside_park_candidates/raw_*_try*.png (build_riverside_park_pixellab.py가 만듦),
      tools/third_party/pixellab_city/ (기존 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대·가로수)
출력: tools/third_party/riverside_park_candidates/ 의 far_view_480x64.png, bank_strip_480x16.png, ground_tiles.png, water_tiles.png,
      prop_*.png, _mock_riverside_park.png(3배)·_mock_riverside_park_1x.png, _sheet_props.png, _sheet_far.png, layout.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pixellab_tiles import read_png, write_png  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "riverside_park_candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
T = (0, 0, 0, 0)
OUTLINE = (40, 30, 48, 255)
GREEN_OL = (28, 62, 50, 255)

# 사용할 PixelLab 시도 번호(재생성하면 여기를 바꾼다)
RAW_FAR = {"far_towers_a": 1, "far_towers_b": 1}
RAW_PROP = {"prop_gym_walker": 1, "prop_gym_bars": 1, "prop_pavilion": 1}


def hsh(*a):
    h = 2166136261
    for v in a:
        h = ((h ^ (v & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    return (h * 1274126177) & 0xFFFFFFFF


class Img:
    def __init__(self, w, h, fill=T):
        self.w, self.h = w, h
        self.p = [[fill] * w for _ in range(h)]

    @classmethod
    def load(cls, path):
        px = read_png(Path(path).read_bytes(), size=None)
        im = cls(len(px[0]), len(px))
        im.p = [[tuple(c) for c in r] for r in px]
        return im

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, c)

    def box(self, x, y, w, h, fill, edge=OUTLINE):
        self.rect(x, y, w, h, edge)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)

    def blit(self, src, x, y):
        for sy in range(src.h):
            for sx in range(src.w):
                c = src.p[sy][sx]
                if c[3] == 0:
                    continue
                if c[3] == 255:
                    self.put(x + sx, y + sy, c)
                else:
                    d = self.p[y + sy][x + sx] if 0 <= x + sx < self.w and 0 <= y + sy < self.h else T
                    a = c[3] / 255
                    self.put(x + sx, y + sy, tuple(int(c[i] * a + d[i] * (1 - a)) for i in range(3)) + (255,))

    def crop(self, x, y, w, h):
        im = Img(w, h)
        im.p = [r[x:x + w] for r in self.p[y:y + h]]
        return im

    def scaled(self, k, bg=None):
        out = Img(self.w * k, self.h * k)
        for y in range(self.h):
            row = []
            for x in range(self.w):
                c = self.p[y][x]
                if bg and c[3] < 255:
                    a = c[3] / 255
                    c = tuple(int(c[i] * a + bg[i] * (1 - a)) for i in range(3)) + (255,)
                row += [c] * k
            for j in range(k):
                out.p[y * k + j] = row[:]
        return out

    def save(self, path):
        write_png(Path(path), self.w, self.h, self.p)


# ---------------------------------------------------------------- 3x5 숫자·글자(자리 표시용)
FONT = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001",
    "5": "111100111001111", "6": "111100111101111", "7": "111001001001001", "8": "111101111101111", "9": "111101111001111",
    "C": "111100100100111", "G": "111100101101111", "A": "111101111101101", "N": "110101101101101", "M": "101111111101101",
    "U": "101101101101111", "-": "000000111000000", "°": "111101111000000", " ": "000000000000000",
}


def text(im, s, x, y, c, k=1):
    for ch in s:
        g = FONT[ch]
        for i, v in enumerate(g):
            if v == "1":
                im.rect(x + (i % 3) * k, y + (i // 3) * k, k, k, c)
        x += 4 * k


# ---------------------------------------------------------------- 그리기 도우미
def line(im, x0, y0, x1, y1, c):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        im.put(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def ring(im, cx, cy, r, c):
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if (r - 0.6) ** 2 <= d <= (r + 0.6) ** 2:
                im.put(x, y, c)


def outline_mask(im, mask_color_test, edge):
    """알파가 있는 칸 중 4방향 이웃에 빈 칸이 있는 칸을 edge 색으로 바꾼다(스프라이트 외곽선)."""
    pts = []
    for y in range(im.h):
        for x in range(im.w):
            if im.p[y][x][3] == 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < im.w and 0 <= ny < im.h) or im.p[ny][nx][3] == 0:
                    pts.append((x, y))
                    break
    for x, y in pts:
        im.p[y][x] = edge


# ---------------------------------------------------------------- 바닥 타일(16x16)
GRASS = [(104, 170, 92), (98, 164, 88), (110, 176, 96)]
GRASS_DK, GRASS_LT = (84, 146, 76), (128, 192, 108)
DIRT = [(206, 176, 134), (200, 170, 128), (210, 182, 140)]
DIRT_DK, DIRT_LT, PEBBLE = (184, 152, 112), (222, 196, 154), (158, 132, 100)


def grass_px(x, y, v):
    c = GRASS[hsh(x // 4, y // 4, v) % 3]
    h = hsh(x, y, v + 5) % 41
    if h == 0:
        c = GRASS_LT
    elif h in (1, 2):
        c = GRASS_DK
    # 풀 한 포기(작은 'v' 모양)
    if (x + 3 * v) % 8 == 2 and (y + 2 * v) % 8 == 4:
        c = GRASS_LT
    if (x + 3 * v) % 8 in (1, 3) and (y + 2 * v) % 8 == 5:
        c = GRASS_DK
    return c + (255,)


def dirt_px(x, y, v):
    c = DIRT[hsh(x // 3, y // 3, v) % 3]
    h = hsh(x, y, v + 11) % 37
    if h == 0:
        c = PEBBLE
    elif h in (1, 2):
        c = DIRT_DK
    elif h == 3:
        c = DIRT_LT
    return c + (255,)


def grass(v):
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, grass_px(x, y, v))
    return im


def dirt(v):
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, dirt_px(x, y, v))
    return im


def trans(mask, diag=0, v=0):
    """잔디 칸에 흙길이 파고든 가장자리 타일. mask: N=1,E=2,S=4,W=8(그쪽 이웃이 흙길). diag(mask==0일 때): NE=1,SE=2,SW=4,NW=8 모서리만 흙길.
    깊이는 가장자리 위치로만 정해져(주기 16) 같은 마스크끼리 이어 붙여도 끊기지 않는다."""
    im = grass(v)
    dep = lambda i, s: 2 + hsh(i // 2, s + 7) % 3  # 2~4px
    for y in range(16):
        for x in range(16):
            d = False
            lip = False
            if mask & 1:
                k = dep(x, 1); d |= y < k; lip |= y == k
            if mask & 4:
                k = dep(x, 3); d |= y >= 16 - k; lip |= y == 15 - k
            if mask & 2:
                k = dep(y, 2); d |= x >= 16 - k; lip |= x == 15 - k
            if mask & 8:
                k = dep(y, 4); d |= x < k; lip |= x == k
            if mask == 0 and diag:
                for bit, (cx, cy) in ((1, (16, -1)), (2, (16, 16)), (4, (-1, 16)), (8, (-1, -1))):
                    if diag & bit:
                        r = 4 + hsh(bit, 3) % 2
                        dd = (x - cx) ** 2 + (y - cy) ** 2
                        d |= dd < r * r
                        lip |= r * r <= dd < (r + 1) ** 2
            if d:
                im.put(x, y, dirt_px(x, y, v))
            elif lip:
                im.put(x, y, GRASS_DK + (255,))
    return im


BIKE = [(190, 104, 88), (184, 98, 84), (196, 110, 94)]
BIKE_DK = (166, 84, 74)


def bike_px(x, y, v):
    c = BIKE[hsh(x // 4, y // 4, v) % 3]
    h = hsh(x, y, v + 3) % 29
    if h == 0:
        c = BIKE_DK
    elif h == 1:
        c = (206, 124, 106)
    return c + (255,)


def bike_top(v, dash):
    """자전거길 윗줄(위쪽 경계석 2px) + 가운데 점선은 아랫줄 맨 아래 1~2px."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, bike_px(x, y, v))
    im.rect(0, 0, 16, 1, (96, 92, 90, 255))
    im.rect(0, 1, 16, 2, (176, 172, 166, 255))
    im.rect(0, 3, 16, 1, (150, 70, 62, 255))
    if dash:
        im.rect(2, 14, 12, 2, (244, 240, 226, 255))
    return im


def bike_bot(v):
    """자전거길 아랫줄: 걷는 길과 가르는 흰 실선 + 어두운 경계 줄."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, bike_px(x, y, v + 4))
    im.rect(0, 12, 16, 2, (244, 240, 226, 255))
    im.rect(0, 14, 16, 2, (112, 70, 62, 255))
    return im


def water(v, near):
    """강물 타일(정적): 멀수록(위) 연하고 가까울수록(아래) 진하다. 잔물결은 가로 짧은 줄."""
    im = Img(16, 16)
    base = (122, 176, 214) if not near else (92, 150, 196)
    lt = (176, 212, 234) if not near else (140, 188, 220)
    dk = (100, 154, 198) if not near else (74, 126, 176)
    for y in range(16):
        for x in range(16):
            c = base
            if (y + hsh(x // 8, v)) % 6 == 0 and hsh(x // 2, y, v) % 3 == 0:
                c = lt
            elif hsh(x, y, v + 2) % 17 == 0:
                c = dk
            im.put(x, y, c + (255,))
    # 반짝임 줄
    for (x, y, w) in ((2 + 5 * v, 4 + 2 * v, 5), (9 - 3 * v, 11 - v, 4)):
        im.rect(x % 12, y % 14, w, 1, (214, 236, 248, 255))
    return im


# ---------------------------------------------------------------- 원경(480x64): 하늘 + 능선 + PixelLab 스카이라인 + 다리 + 물 + 갈대
def sky_layer():
    im = Img(480, 64)
    top, hor = (146, 194, 232), (216, 234, 246)
    for y in range(34):
        t = y / 33
        c = tuple(int(top[i] * (1 - t) + hor[i] * t) for i in range(3)) + (255,)
        for x in range(480):
            # 4행 단위 디더로 띠를 부드럽게
            if hsh(x, y) % 4 == 0 and y % 4 == 3:
                c2 = tuple(min(255, v + 4) for v in c[:3]) + (255,)
                im.put(x, y, c2)
            else:
                im.put(x, y, c)
    # 구름(도트 덩이)
    for (cx, cy, w) in ((60, 8, 30), (170, 14, 22), (250, 6, 36), (330, 16, 24), (440, 10, 20)):
        for dx in range(-w // 2, w // 2):
            hgt = max(1, int(4 * (1 - (abs(dx) / (w / 2)) ** 2) + (hsh(dx, cx) % 2)))
            for dy in range(hgt):
                im.put(cx + dx, cy + dy, (246, 250, 254, 255) if dy < hgt - 1 else (226, 238, 248, 255))
    # 먼 산 능선(코드): 사인 합 + 계단
    for x in range(480):
        h = 15 + int(5 * __import__("math").sin(x / 37.0) + 3 * __import__("math").sin(x / 15.0 + 1.3) + 2 * __import__("math").sin(x / 7.0))
        for y in range(h, 33):
            c = (152, 184, 196, 255) if y > h + 1 else (132, 166, 182, 255)
            im.put(x, y, c)
    return im


def crop_skyline(name):
    """PixelLab 스카이라인(240x48): 위 3행을 자르고 36행까지(물 반사 제외)만 쓴다. 강둑이 y32가 되게 y=-3에 놓는다."""
    src = Img.load(OUT / f"raw_{name}_try{RAW_FAR[name]}.png")
    return src.crop(0, 3, 240, 33)  # 33행: 원본 y3~y35 → 장면 y0~y32


def bridge(im):
    """다리(코드): 측면 거더 + 교각 + 난간 + 얇은 아치. 실제 다리 이름·모양을 따르지 않는다."""
    deck_y = 33
    steel, steel_dk, steel_lt = (112, 126, 146, 255), (70, 80, 98, 255), (166, 180, 196, 255)
    im.rect(0, deck_y - 3, 480, 1, steel_dk)     # 난간 윗줄
    im.rect(0, deck_y - 2, 480, 1, steel_lt)
    for x in range(2, 480, 6):                   # 난간 기둥
        im.rect(x, deck_y - 3, 1, 3, steel_dk)
    im.rect(0, deck_y, 480, 3, steel)            # 상판
    im.rect(0, deck_y, 480, 1, steel_lt)
    im.rect(0, deck_y + 3, 480, 1, steel_dk)
    piers = [44, 124, 204, 284, 364, 444]
    for px in piers:
        im.rect(px - 4, deck_y + 4, 8, 17, steel)
        im.rect(px - 4, deck_y + 4, 8, 1, steel_lt)
        im.rect(px - 4, deck_y + 4, 1, 17, steel_lt)
        im.rect(px + 3, deck_y + 4, 1, 17, steel_dk)
        im.rect(px - 5, deck_y + 20, 10, 2, (210, 230, 244, 255))  # 물에 닿는 거품
    for i in range(len(piers) - 1):              # 교각 사이 얇은 아치(거더 밑)
        x0, x1 = piers[i] + 4, piers[i + 1] - 4
        mid, wid = (x0 + x1) / 2, (x1 - x0) / 2
        for x in range(x0, x1 + 1):
            t = (x - mid) / wid
            y = deck_y + 4 + int(7 * (1 - t * t) ** 0.5 * 0 + 6 * (t * t))
            im.rect(x, y, 1, 2, steel_dk)
    return im


def reeds(im, xs, y):
    """강둑 아래 갈대(코드): 기둥 + 부들 끝."""
    for x in xs:
        for i, dx in enumerate((-2, 0, 2, 4)):
            top = y - 6 - hsh(x, i) % 4
            line(im, x + dx // 2, y, x + dx, top, (86, 130, 72, 255))
            im.rect(x + dx - 1 + (dx > 0), top - 3, 2, 4, (120, 84, 60, 255)) if i % 2 == 0 else None


def far_view():
    im = sky_layer()
    left, right = crop_skyline("far_towers_b"), crop_skyline("far_towers_a")
    im.blit(left, 0, 0)
    im.blit(right, 240, 0)
    for r in (2, 3):  # 물(타일 정렬: 행 2·3)
        for c in range(30):
            im.blit(water(hsh(c, r) % 3, r == 3), c * 16, r * 16)
    # 강둑 바로 밑 그림자 줄
    im.rect(0, 32, 480, 1, (60, 100, 130, 255))
    bridge(im)
    reeds(im, [30, 150, 262, 330, 470], 63)
    return im


def bank_strip():
    """강둑 석축 480x16: 윗 8px만(아래는 투명). 물과 맞닿는 어두운 줄 + 돌블록 + 갓돌, 오른쪽에 물가로 내려가는 계단."""
    im = Img(480, 16)
    for x in range(480):
        im.put(x, 0, (58, 82, 108, 255))
        for y in (1, 2, 3, 4, 5):
            row = (y - 1) // 3
            off = row * 5
            joint = (y - 1) % 3 == 2 or (x + off) % 12 == 11
            c = (126, 126, 130, 255) if joint else [(170, 168, 164, 255), (160, 158, 156, 255), (176, 174, 168, 255)][hsh((x + off) // 12, row) % 3]
            im.put(x, y, c)
        im.put(x, 6, (196, 192, 184, 255))
        im.put(x, 7, (120, 100, 88, 255))
    for x in range(14, 480, 52):  # 풀 틈
        im.rect(x, 6, 8, 2, (84, 140, 76, 255)); im.rect(x + 1, 5, 2, 1, (104, 164, 90, 255)); im.rect(x + 5, 5, 2, 1, (104, 164, 90, 255))
    for i in range(4):  # 계단(x416~448): 아래로 갈수록 좁아지는 가로 줄
        im.rect(416 + i * 2, 1 + i, 32 - i * 4, 1, (210, 206, 198, 255))
        im.rect(416 + i * 2, 2 + i, 32 - i * 4, 1, (110, 108, 112, 255))
    return im


# ---------------------------------------------------------------- 소품(코드)
def leafy_tree(v):
    """활엽수 48x56: 겹친 원 캔버스 + 빛 방향 4단 음영 + 줄기."""
    im = Img(48, 56)
    circles = [[(24, 20, 17), (12, 28, 11), (36, 28, 11), (24, 33, 12)], [(24, 18, 16), (11, 26, 10), (37, 25, 11), (22, 32, 12), (34, 33, 9)]][v % 2]
    im.rect(21, 38, 6, 18, OUTLINE)
    im.rect(22, 38, 4, 17, (120, 84, 60, 255))
    im.rect(22, 38, 1, 17, (150, 108, 78, 255))
    im.rect(18, 53, 12, 3, OUTLINE); im.rect(19, 53, 10, 2, (104, 72, 54, 255))
    cols = [(46, 104, 62, 255), (64, 134, 74, 255), (90, 164, 88, 255), (122, 190, 106, 255)]
    layer = Img(48, 56)
    for y in range(56):
        for x in range(48):
            for (cx, cy, r) in circles:
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    light = ((cx - x) * 0.45 + (cy - y) * 0.75) / r + (hsh(x, y, v) % 5 - 2) * 0.12
                    layer.put(x, y, cols[max(0, min(3, int((light + 1.1) * 1.7)))])
                    break
    for (x, y) in ((14, 22), (30, 14), (24, 30), (36, 26), (18, 34)):  # 잎 뭉치 어두운 점
        layer.rect(x, y, 3, 2, cols[0]) if layer.p[y][x][3] else None
    outline_mask(layer, None, GREEN_OL)
    im.blit(layer, 0, 0)
    return im


def pine():
    """소나무 계열 32x56: 삼각 층 3단 + 줄기."""
    im = Img(32, 56)
    im.rect(14, 44, 4, 12, OUTLINE); im.rect(15, 44, 2, 11, (112, 78, 58, 255))
    layer = Img(32, 56)
    for (top, bot, hw) in ((2, 20, 12), (12, 32, 14), (24, 46, 16)):
        for y in range(top, bot):
            w = int(hw * (y - top + 2) / (bot - top + 2))
            for x in range(16 - w, 16 + w):
                t = (x - (16 - w)) / max(1, 2 * w)
                c = [(36, 92, 62, 255), (52, 116, 74, 255), (74, 142, 88, 255)][0 if t > 0.62 else (1 if t > 0.3 else 2)]
                if hsh(x, y) % 9 == 0:
                    c = (36, 92, 62, 255)
                layer.put(x, y, c)
    outline_mask(layer, None, GREEN_OL)
    im.blit(layer, 0, 0)
    return im


def flowerbed(kind):
    """화단 32x16: 돌 테두리 + 흙 + 꽃."""
    im = Img(32, 16)
    im.rect(0, 5, 32, 11, OUTLINE)
    im.rect(1, 6, 30, 8, (112, 80, 62, 255))
    im.rect(1, 14, 30, 1, (150, 150, 146, 255))
    im.rect(1, 6, 30, 1, (170, 168, 160, 255))
    pal = [[(244, 120, 160), (250, 214, 90), (255, 255, 255)], [(150, 110, 210), (255, 255, 255), (250, 214, 90)], [(228, 70, 66), (250, 170, 60), (255, 236, 150)]][kind % 3]
    for x in range(2, 30, 3):
        y = 4 + hsh(x, kind) % 4
        im.rect(x, y + 2, 1, 5, (60, 124, 66, 255))
        im.rect(x - 1, y, 3, 3, OUTLINE)
        im.rect(x, y + 1, 1, 1, pal[hsh(x, kind + 2) % 3] + (255,))
        im.put(x - 1, y + 1, pal[hsh(x, kind + 2) % 3] + (255,)); im.put(x + 1, y + 1, pal[hsh(x, kind + 2) % 3] + (255,)); im.put(x, y, pal[hsh(x, kind + 2) % 3] + (255,))
    return im


def hedge():
    """낮은 생울타리 32x16."""
    im = Img(32, 16)
    im.rect(0, 4, 32, 12, GREEN_OL)
    for y in range(5, 15):
        for x in range(1, 31):
            c = [(52, 116, 66, 255), (70, 140, 80, 255), (92, 166, 92, 255)][min(2, (hsh(x // 2, y // 2) % 3 + (1 if y < 8 else 0)) % 3 + (1 if y < 7 else 0))]
            im.put(x, y, c)
    for x in range(1, 31, 4):
        im.put(x, 4, GREEN_OL); im.put(x + 1, 3, GREEN_OL)
        im.put(x + 1, 4, (92, 166, 92, 255))
    return im


def pampas():
    """억새 16x24: 가는 줄기 부채꼴 + 은빛 이삭."""
    im = Img(16, 24)
    for i, tx in enumerate((1, 4, 7, 10, 13)):
        top = 3 + hsh(tx, 5) % 5
        line(im, 8, 23, tx + 1, top + 4, (110, 142, 84, 255))
        for dy in range(4):
            im.rect(tx, top + dy, 3, 1, (232, 224, 196, 255) if dy < 3 else (200, 190, 160, 255))
        im.put(tx + 1, top - 1, (246, 240, 220, 255))
    im.rect(5, 21, 6, 3, (96, 130, 76, 255))
    return im


def bike_glyph():
    """자전거길 바닥 표시 16x16(흰 자전거 그림)."""
    im = Img(16, 16)
    w = (246, 242, 230, 255)
    ring(im, 4, 11, 3, w); ring(im, 12, 11, 3, w)
    line(im, 4, 11, 8, 6, w); line(im, 8, 6, 12, 11, w); line(im, 4, 11, 7, 11, w); line(im, 7, 11, 8, 6, w)
    line(im, 6, 5, 9, 5, w); line(im, 12, 11, 11, 4, w); line(im, 10, 4, 13, 4, w)
    return im


def lane_arrow():
    im = Img(16, 8)
    w = (246, 242, 230, 255)
    im.rect(1, 3, 10, 2, w)
    for i in range(4):
        im.rect(10 + i, 3 - (3 - i), 1, 2 + 2 * (3 - i), w)
    return im


def blanket():
    """피크닉 돗자리 32x20(바닥에 깔림, 걸을 수 있음)."""
    im = Img(32, 20)
    for y in range(20):
        for x in range(32):
            c = (232, 90, 82, 255) if ((x // 4) + (y // 4)) % 2 == 0 else (250, 244, 232, 255)
            im.put(x, y, c)
    im.rect(0, 0, 32, 1, (176, 60, 58, 255)); im.rect(0, 19, 32, 1, (176, 60, 58, 255))
    im.rect(0, 0, 1, 20, (176, 60, 58, 255)); im.rect(31, 0, 1, 20, (176, 60, 58, 255))
    im.rect(21, 5, 7, 5, OUTLINE); im.rect(22, 6, 5, 3, (196, 150, 96, 255))  # 바구니
    for (x, y) in ((4, 6), (8, 10)):
        im.rect(x, y, 4, 4, OUTLINE); im.rect(x + 1, y + 1, 2, 2, (240, 200, 70, 255))
    return im


def billboard():
    im = Img(116, 36)
    im.box(0, 0, 116, 36, (30, 34, 44, 255), (16, 18, 24, 255))
    im.rect(3, 3, 110, 30, (22, 26, 34, 255))
    text(im, "24°C", 10, 9, (255, 176, 40, 255), 4)
    return im


def name_sign():
    """파란 도로 표지판 자리 표시(ADR-103: 128x45 면 + 기둥 10 = 55). 글자는 3x5 임시 영문, 실제는 갈무리 한글."""
    im = Img(128, 55)
    for x in (24, 100):
        im.rect(x, 40, 4, 15, (70, 70, 78, 255)); im.rect(x, 40, 1, 15, (110, 110, 118, 255))
    im.rect(0, 0, 128, 45, OUTLINE)
    im.rect(1, 1, 126, 43, (255, 255, 255, 255))
    im.rect(3, 3, 122, 39, (30, 92, 168, 255))
    text(im, "GANGNAM-GU", 20, 12, (255, 255, 255, 255), 2)
    for x in range(40, 88, 6):
        im.rect(x, 30, 4, 2, (255, 255, 255, 255))
    for (x, y) in ((0, 0), (127, 0), (0, 44), (127, 44)):
        im.put(x, y, T)
    return im


def load_city(name):
    return Img.load(CITY / f"{name}.png")


# ---------------------------------------------------------------- 바닥 격자(30x20, 행 4부터 바닥)
def lawn_rows():
    left = {13: (1, 9), 14: (0, 10), 15: (0, 10), 16: (0, 10), 17: (1, 9)}
    right = {13: (21, 28), 14: (19, 29), 15: (19, 29), 16: (19, 29), 17: (20, 28)}
    return left, right


def ground_grid():
    """각 칸 종류: G 잔디 / D 흙길 / B 자전거길. 반환: 20행 x 30열(0~3행은 원경이라 ' ')."""
    left, right = lawn_rows()
    g = [[" "] * 30 for _ in range(4)]
    for r in range(4, 20):
        row = ["D"] * 30
        if r <= 8:
            row = ["G"] * 30
            if r >= 5:
                row[26] = row[27] = "D"       # 강둑 계단으로 올라가는 흙 샛길
        elif r in (9, 10):
            row = ["B"] * 30
        elif r in left:
            for c in range(left[r][0], left[r][1] + 1):
                row[c] = "G"
            for c in range(right[r][0], right[r][1] + 1):
                row[c] = "G"
        g.append(row)
    return g


def build_ground():
    grid = ground_grid()
    tiles = {}  # 이름 → 타일 (타일셋 시트용, 처음 쓰일 때 등록)

    def reg(name, im):
        tiles.setdefault(name, im)
        return tiles[name]

    for v in range(3):
        reg(f"grass{v}", grass(v)); reg(f"dirt{v}", dirt(v))
    reg("bike_top_dash", bike_top(0, True)); reg("bike_top", bike_top(1, False)); reg("bike_bot", bike_bot(0)); reg("bike_bot1", bike_bot(1))
    g = Img(480, 320)
    for r in range(4, 20):
        for c in range(30):
            t = grid[r][c]
            v = hsh(c, r) % 3
            if t == "D":
                im = tiles[f"dirt{v}"]
            elif t == "B":
                im = tiles["bike_top_dash" if (r == 9 and c % 2 == 0) else "bike_top"] if r == 9 else tiles["bike_bot" if c % 2 == 0 else "bike_bot1"]
            else:
                def isd(cc, rr):
                    return 0 <= cc < 30 and 4 <= rr < 20 and grid[rr][cc] == "D"
                m = (1 if isd(c, r - 1) else 0) | (2 if isd(c + 1, r) else 0) | (4 if isd(c, r + 1) else 0) | (8 if isd(c - 1, r) else 0)
                dg = 0
                if m == 0:
                    dg = (1 if isd(c + 1, r - 1) else 0) | (2 if isd(c + 1, r + 1) else 0) | (4 if isd(c - 1, r + 1) else 0) | (8 if isd(c - 1, r - 1) else 0)
                if m == 0 and dg == 0:
                    im = tiles[f"grass{v}"]
                else:
                    im = reg(f"trans_{m}_{dg}", trans(m, dg, 0))
            g.blit(im, c * 16, r * 16)
    return tiles, g, grid


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    far = far_view()
    far.save(OUT / "far_view_480x64.png")
    strip = bank_strip()
    strip.save(OUT / "bank_strip_480x16.png")
    wt = Img(16 * 6, 16)
    for i in range(6):
        wt.blit(water(i % 3, i >= 3), i * 16, 0)
    wt.save(OUT / "water_tiles.png")
    tiles, ground, grid = build_ground()
    names = sorted(tiles)
    sheet = Img(16 * len(names), 16)
    for i, n in enumerate(names):
        sheet.blit(tiles[n], i * 16, 0)
    sheet.save(OUT / "ground_tiles.png")

    props = {"prop_tree_a": leafy_tree(0), "prop_tree_b": leafy_tree(1), "prop_pine": pine(), "prop_flowerbed_pink": flowerbed(0),
             "prop_flowerbed_violet": flowerbed(1), "prop_flowerbed_red": flowerbed(2), "prop_hedge": hedge(), "prop_pampas": pampas(),
             "prop_bike_glyph": bike_glyph(), "prop_lane_arrow": lane_arrow(), "prop_blanket": blanket()}
    for n, k in RAW_PROP.items():
        props[n] = Img.load(OUT / f"raw_{n}_try{k}.png")
    for n, im in props.items():
        if n not in RAW_PROP:
            im.save(OUT / f"{n}.png")
    lamp, bench, vend = load_city("streetlight"), load_city("bench_long"), load_city("vending")
    trash, rack, post = load_city("trash_bin"), load_city("bike_rack"), load_city("postbox")
    stree = load_city("street_tree")

    objs = []
    draw_list = []

    def place(kind, img, x, y, note="", block=True, flat=False):
        d = y if flat else y + img.h
        objs.append({"name": kind, "x": x, "y": y, "w": img.w, "h": img.h, "depth_y": d, "blocks": block and not flat, "note": note})
        draw_list.append((d, len(draw_list), img, x, y))

    # --- 바닥에 깔리는 것(통행 가능): 자전거길 표시, 돗자리
    place("lane_mark", props["prop_bike_glyph"], 72, 148, "자전거길 바닥 자전거 그림", flat=True)
    place("lane_mark", props["prop_lane_arrow"], 112, 150, "자전거길 화살표(→)", flat=True)
    place("lane_mark", props["prop_bike_glyph"], 344, 164, "자전거길 바닥 자전거 그림", flat=True)
    place("lane_mark", props["prop_lane_arrow"], 304, 166, "자전거길 화살표(←, 목업은 같은 그림)", flat=True)
    place("blanket", props["prop_blanket"], 312, 108, "피크닉 돗자리(통행 가능)", flat=True)
    # --- 위쪽 잔디밭(y80~144)
    place("tree_a", props["prop_tree_a"], 0, 70, "활엽수(왼쪽 틀, 밑동 1칸)")
    place("pine", props["prop_pine"], 44, 88, "소나무 계열")
    place("tree_b", props["prop_tree_b"], 432, 72, "활엽수(오른쪽 틀)")
    place("pine", props["prop_pine"], 392, 94, "소나무 계열")
    place("streetlight", lamp, 100, 112, "가로등(밤 불빛 자리)")
    place("streetlight", lamp, 360, 104, "가로등(밤 불빛 자리)")
    place("pampas", props["prop_pampas"], 92, 80, "억새")
    place("pampas", props["prop_pampas"], 288, 78, "억새")
    place("pampas", props["prop_pampas"], 366, 76, "억새")
    place("flowerbed", props["prop_flowerbed_pink"], 104, 128, "화단(이름판 왼쪽)")
    place("flowerbed", props["prop_flowerbed_violet"], 268, 128, "화단(이름판 오른쪽)")
    place("hedge", props["prop_hedge"], 16, 128, "생울타리")
    place("trash_bin", trash, 340, 128, "쓰레기통")
    # --- 걷는 길(y176~)
    place("bench", bench, 96, 180, "벤치(강 쪽을 향함)")
    place("bench", bench, 288, 180, "벤치")
    place("streetlight", lamp, 20, 176, "가로등(밤 불빛 자리)")
    place("streetlight", lamp, 200, 180, "가로등(밤 불빛 자리)")
    place("streetlight", lamp, 440, 190, "가로등(밤 불빛 자리)")
    place("vending", vend, 400, 180, "자판기")
    place("trash_bin", trash, 376, 196, "쓰레기통")
    place("bike_rack", rack, 232, 206, "자전거 거치대")
    # --- 왼쪽 잔디: 운동기구
    place("tree_a", props["prop_tree_a"], 0, 218, "활엽수(왼쪽 아래 틀)")
    place("gym", props["prop_gym_walker"], 52, 238, "운동기구(허리돌리기·PixelLab)")
    place("gym", props["prop_gym_bars"], 108, 238, "운동기구(철봉·평행봉, PixelLab)")
    place("flowerbed", props["prop_flowerbed_red"], 56, 214, "화단")
    place("pampas", props["prop_pampas"], 164, 250, "억새")
    # --- 가운데 길 벤치, 오른쪽 잔디: 정자
    place("bench", bench, 200, 244, "벤치")
    place("pavilion", props["prop_pavilion"], 344, 222, "정자(PixelLab)")
    place("flowerbed", props["prop_flowerbed_pink"], 400, 242, "화단")
    place("tree_b", props["prop_tree_b"], 432, 216, "활엽수(오른쪽 아래 틀)")
    place("pine", props["prop_pine"], 312, 228, "소나무 계열")
    place("hedge", props["prop_hedge"], 380, 262, "생울타리")
    place("pampas", props["prop_pampas"], 268, 256, "억새")
    place("postbox", post, 424, 190, "우체통")

    scene = Img(480, 320, (0, 0, 0, 255))
    scene.blit(ground, 0, 0)
    scene.rect(0, 0, 480, 64, (0, 0, 0, 255))
    scene.blit(far, 0, 0)
    scene.blit(strip, 0, 64)
    for _, _, img, x, y in sorted(draw_list, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    scene.blit(name_sign(), 200 - 64, 144 - 55)
    scene.blit(billboard(), 362, 2)
    objs.append({"name": "place_sign", "x": 112, "y": 64, "w": 176, "h": 80, "note": "이름판 슬롯(판은 슬롯 아래 가운데)"})
    objs.append({"name": "billboard", "x": 362, "y": 2, "w": 116, "h": 36, "note": "전광판(기온)"})
    scene.save(OUT / "_mock_riverside_park_1x.png")
    scene.scaled(3).save(OUT / "_mock_riverside_park.png")
    layout = {"map": [30, 20], "tile": 16,
              "far_view": {"layer": "far_view_480x64.png (0,0)", "bank_strip": "bank_strip_480x16.png (0,64, 위 8px만)"},
              "ground_rows": ["".join(r) for r in grid],
              "ground_legend": {"G": "잔디(흙길 접경은 trans_* 타일)", "D": "흙길", "B": "자전거길(9행 윗줄·10행 아랫줄·흰 실선)", " ": "원경(0~3행)"},
              "water_rows": [2, 3], "spawn_row": 18, "objects": objs}
    (OUT / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=1))

    # 확인 시트: 원경 + 소품
    sh = Img(500, 64 + 2 * 8 + 40, (214, 208, 196, 255))
    sh.blit(far, 10, 8)
    sh.scaled(3).save(OUT / "_sheet_far.png")
    pn = ["prop_tree_a", "prop_tree_b", "prop_pine", "prop_flowerbed_pink", "prop_flowerbed_violet", "prop_flowerbed_red", "prop_hedge",
          "prop_pampas", "prop_bike_glyph", "prop_lane_arrow", "prop_blanket", "prop_gym_walker", "prop_gym_bars", "prop_pavilion"]
    sh2 = Img(10 + sum(props[n].w + 8 for n in pn) + 10, 56 + 16 + 16 + 24, (214, 208, 196, 255))
    x = 10
    for n in pn:
        sh2.blit(props[n], x, 8); x += props[n].w + 8
    for i, n in enumerate(names):
        if 10 + i * 20 + 16 < sh2.w:
            sh2.blit(tiles[n], 10 + i * 20, 72)
    sh2.scaled(3).save(OUT / "_sheet_props.png")


if __name__ == "__main__":
    main()

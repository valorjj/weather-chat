#!/usr/bin/env python3
"""T70: alley_market 을지로 변형(레트로 골목 '힙지로', 변형 3, ADR-147·148) 조립. 표준 라이브러리만, 결정적(재실행 바이트 동일).

PixelLab 호출 없음(원본은 tools/third_party/pixellab_euljiro/ 에 있고, 호출은 tools/build_euljiro_pixellab.py 로 한다). 코드 도트 + PixelLab 외벽 2장(공구상가·조명가게)을 합친다.
바닥·담장·발밑 띠·소품 일부는 기존 alley_market 것을 그대로 쓴다(tools/build_alley_market.py). 기존 변형 0~2 의 출력은 바꾸지 않는다.
간판 글자는 업종 단어(인쇄·공구·조명·노가리)만 쓴다 — 실제 상호·브랜드·로고 없음. 글자는 갈무리11 11x11 비트맵(OFL).

출력(client/public/assets/):
  decor/alley_row_v3.png      480x64 하늘 + 낡은 상가 외벽 줄(인쇄소·공구상가·노가리·조명가게, 셔터·타일·실외기·전선·세로 간판)
  decor/alley_glow_v3.png     480x64 밤 불빛(창·네온·백열등)을 미리 구운 덧그림(더하기 합성). 이름판 슬롯은 마스크
  decor/eul_table.png         64x32 골목 포장마차풍 플라스틱 테이블 + 의자 4칸(앉을 수 있다: 서버 SEAT_DECOR)
  decor/eul_crates.png        32x32 맥주 박스 더미
  maps/alley_market_v3.json   30x20 맵(바닥·슬롯·충돌 규칙은 기존 골목 변형과 같다)
  client/src/game/eulNight.ts 밤 백열등 위치(자동 생성)
실행: python3 tools/build_euljiro.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_alley_market as A  # noqa: E402
from build_alley_market_candidates import OUTLINE, Img, hsh  # noqa: E402

ROOT = A.ROOT
ASSETS = A.ASSETS
RAW = ROOT / "tools" / "third_party" / "pixellab_euljiro"
SKY = ROOT / "tools" / "third_party" / "pixellab_city" / "street_candidates" / "skyline_2_480x32.png"
VARIANT = 3
RW, RH = 480, 64

# ---------------------------------------------------------------- 갈무리 글자 11x11(브라우저 캔버스로 12px 격자에서 갈무리; A.GLYPHS 와 같은 규칙)
GLYPHS = {
    "인": ["00111000010", "01000100010", "10000010010", "10000010010", "01000100010", "00111000010", "00000000010", "01000000010", "01000000000", "01000000000", "01111111110"],
    "쇄": ["00010001010", "00010001010", "00101001010", "00101001010", "01000101010", "10000011110", "00010001010", "00010001010", "00010001010", "11111111010", "00000001010"],
    "공": ["01111111110", "00000000010", "00000100010", "00000100010", "00000100000", "11111111111", "00000000000", "00111111100", "01000000010", "01000000010", "00111111100"],
    "구": ["01111111110", "00000000010", "00000000010", "00000000010", "00000000100", "11111111111", "00000100000", "00000100000", "00000100000", "00000100000", "00000100000"],
    "조": ["01111111110", "00000100000", "00000100000", "00001010000", "00010001000", "01100000110", "00000100000", "00000100000", "00000100000", "11111111111", "00000000000"],
    "명": ["11111100010", "10000101110", "10000100010", "10000101110", "10000100010", "11111100010", "00000000000", "00111111100", "01000000010", "01000000010", "00111111100"],
    "노": ["01000000000", "01000000000", "01000000000", "01000000000", "01000000000", "01000000000", "01111111110", "00000100000", "00000100000", "11111111111", "00000000000"],
    "가": ["11111100010", "00000100010", "00000100010", "00000100010", "00000100010", "00001000011", "00001000010", "00010000010", "00100000010", "11000000010", "00000000010"],
    "리": ["11111100010", "00000100010", "00000100010", "00000100010", "11111100010", "10000000010", "10000000010", "10000000010", "10000000010", "11111110010", "00000000010"],
}
GW = 11


def px(r, g, b, a=255):
    return (r, g, b, a)


def glyphs(im, s, x, y, col, vertical=False):
    """글자를 가로 또는 세로로 쓴다(글자 11x11, 사이 1칸)."""
    for ch in s:
        for gy, row in enumerate(GLYPHS[ch]):
            for gx, v in enumerate(row):
                if v == "1":
                    im.put(x + gx, y + gy, col)
        if vertical:
            y += GW + 1
        else:
            x += GW + 1


def text_len(s):
    return (GW + 1) * len(s) - 1


# ---------------------------------------------------------------- 낡은 상가 그리기 도구
TILE_WALLS = [  # 타일 외벽 색: (면, 줄눈, 얼룩)
    ((214, 200, 168), (176, 162, 132), (190, 174, 140)),
    ((166, 192, 176), (126, 152, 138), (140, 166, 150)),
    ((204, 168, 154), (166, 130, 118), (180, 142, 128)),
    ((198, 200, 196), (156, 158, 154), (170, 170, 164)),
]
INK = px(34, 30, 40)
WIRE = px(30, 28, 38)
GLASS = px(78, 118, 134)
GLASS_HI = px(120, 160, 172)
LIGHT_ON = []  # 밤 불빛 목록(채우면서 모은다): ("win"|"neon"|"bulb"|"door", cx, cy, 색)


def tile_wall(im, x0, y0, w, h, kind, seed):
    face, joint, stain = TILE_WALLS[kind]
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            c = face
            if (x - x0) % 5 == 4 or (y - y0) % 5 == 4:
                c = joint
            elif hsh(x, y, seed) % 29 == 0:
                c = stain
            im.put(x, y, px(*c))
    for k in range(3):  # 빗물 자국 세로줄
        sx = x0 + 3 + hsh(seed, k, 5) % max(1, w - 6)
        sy = y0 + hsh(seed, k, 6) % max(1, h // 2)
        for y in range(sy, min(y0 + h, sy + 6 + hsh(seed, k, 7) % 9)):
            im.put(sx, y, px(*stain))


def window(im, x, y, w, h, bars=True, lit=False):
    im.rect(x - 1, y - 1, w + 2, h + 2, px(236, 232, 220))  # 창틀
    im.rect(x, y, w, h, INK)
    im.rect(x + 1, y + 1, w - 2, h - 2, px(*GLASS))
    im.rect(x + 1, y + 1, w - 2, 1, px(*GLASS_HI))
    if bars:
        for bx in range(x + 2, x + w - 1, 3):
            im.rect(bx, y + 1, 1, h - 2, px(60, 56, 64))
    im.rect(x - 2, y + h + 1, w + 4, 1, px(150, 144, 136))  # 창턱
    if lit:
        LIGHT_ON.append(("win", x + w // 2, y + h // 2, (w, h)))


def ac_unit(im, x, y):
    im.rect(x, y, 11, 8, INK)
    im.rect(x + 1, y + 1, 9, 6, px(214, 208, 194))
    im.rect(x + 2, y + 2, 4, 4, px(70, 66, 72))
    im.put(x + 3, y + 3, px(150, 146, 150))
    im.rect(x + 7, y + 2, 2, 1, px(120, 116, 120))
    im.rect(x + 7, y + 4, 2, 1, px(120, 116, 120))
    im.rect(x + 2, y + 8, 1, 2, INK)
    im.rect(x + 8, y + 8, 1, 2, INK)


def shutter(im, x, y, w, h, color, open_px=0):
    """롤 셔터(가로 골). open_px>0 이면 위쪽이 말려 올라가 안쪽 어둠이 보인다."""
    base, hi, lo = color
    im.rect(x - 1, y - 1, w + 2, h + 1, INK)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            c = base if (yy - y) % 3 else hi
            if hsh(xx, yy, 41) % 23 == 0:
                c = lo
            im.put(xx, yy, px(*c))
    if open_px:
        im.rect(x, y, w, open_px, px(36, 30, 38))
        for k in range(2):  # 안쪽 종이 뭉치
            im.rect(x + 3 + k * (w // 2), y + open_px - 4, 7, 4, px(232, 228, 214))
            im.rect(x + 3 + k * (w // 2), y + open_px - 4, 7, 1, px(190, 186, 176))
        im.rect(x, y + open_px, w, 2, px(*lo))
    im.rect(x + w // 2 - 2, y + h - 3, 4, 2, px(60, 56, 56))  # 손잡이 자국


def plate(im, x, y, w, h, fill, edge, s, col, vertical=False):
    im.rect(x, y, w, h, edge)
    im.rect(x + 1, y + 1, w - 2, h - 2, fill)
    if vertical:
        glyphs(im, s, x + (w - GW) // 2, y + 2, col, True)
    else:
        glyphs(im, s, x + (w - text_len(s)) // 2, y + (h - GW) // 2, col)


def vertical_sign(im, x, y, s, fill, col):
    """건물 옆으로 튀어나온 세로 간판(글자 위→아래). 윗·아랫 고정대."""
    h = text_len(s) + 4
    im.rect(x + 6, y - 3, 2, 3, INK)
    plate(im, x, y, GW + 4, h, fill, INK, s, col, True)
    im.rect(x + 6, y + h, 2, 3, INK)
    LIGHT_ON.append(("bulb", x + (GW + 4) // 2, y + h // 2, (GW + 4, h)))


def neon_sign(im, x, y, s, col, back=INK, vertical=False):
    """어두운 판 위에 네온 글자. 밤에는 같은 색이 번진다."""
    w, h = (GW + 6, text_len(s) + 6) if vertical else (text_len(s) + 6, GW + 6)
    im.rect(x, y, w, h, back)
    im.rect(x + 1, y + 1, w - 2, h - 2, px(26, 22, 34))
    glyphs(im, s, x + 3, y + 3, px(*col), vertical)
    LIGHT_ON.append(("neon", x + w // 2, y + h // 2, (w, h, col)))


def wire(im, x0, y0, x1, y1, sag):
    n = max(1, abs(x1 - x0))
    for i in range(n + 1):
        t = i / n
        im.put(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)), WIRE)


def parapet(im, x0, x1, y):
    im.rect(x0, y, x1 - x0, 3, INK)
    im.rect(x0, y + 1, x1 - x0, 1, px(170, 166, 158))
    im.rect(x0, y + 2, x1 - x0, 1, px(110, 106, 102))


# ---------------------------------------------------------------- 상가 건물(코드)
SHUT_GRAY = ((128, 132, 134), (152, 156, 158), (98, 102, 104))
SHUT_GREEN = ((70, 112, 92), (92, 136, 112), (50, 84, 70))
SHUT_BLUE = ((88, 112, 148), (112, 138, 172), (64, 86, 118))


def print_shop(im, x0, w, top, wall, shut, seed):
    """3층 인쇄소: 타일 외벽, 창살 창 2층, 실외기, 반쯤 올라간 셔터, 세로 간판. top=지붕 선 y."""
    tile_wall(im, x0, top + 3, w, RH - top - 3, wall, seed)
    parapet(im, x0, x0 + w, top)
    window(im, x0 + 8, top + 8, 14, 9, lit=True)
    window(im, x0 + w - 30, top + 8, 14, 9)
    window(im, x0 + 8, top + 26, 14, 9)
    window(im, x0 + w - 30, top + 26, 14, 9, lit=True)
    ac_unit(im, x0 + 30, top + 25)
    sh_y = RH - 21
    shutter(im, x0 + 5, sh_y, w - 22, 21, shut, 6)
    im.rect(x0 + 3, sh_y - 3, w - 18, 3, px(60, 56, 62))  # 셔터 박스
    vertical_sign(im, x0 + w - 17, top + 15, "인쇄", px(244, 224, 150), px(186, 34, 38))


def tool_top(im, x0, w, top, wall, seed):
    """공구상가 PixelLab 외벽 위에 얹는 윗단(타일 벽 + 창)."""
    tile_wall(im, x0, top + 3, w, 16 - top - 3 + 2, wall, seed)
    parapet(im, x0, x0 + w, top)
    window(im, x0 + 10, top + 6, 13, 7, lit=True)
    window(im, x0 + w - 26, top + 6, 13, 7)


def hall_shop(im, x0, w, top, wall, shut, seed, word):
    """가운데(이름판에 가려지는 자리) 상가: 셔터 + 가로 간판."""
    tile_wall(im, x0, top + 3, w, RH - top - 3, wall, seed)
    parapet(im, x0, x0 + w, top)
    window(im, x0 + 9, top + 9, 14, 9)
    window(im, x0 + w - 24, top + 9, 14, 9, lit=True)
    window(im, x0 + 9, top + 26, 14, 9, lit=True)
    ac_unit(im, x0 + w - 24, top + 27)
    shutter(im, x0 + 6, RH - 21, w - 12, 21, shut, 5)
    plate(im, x0 + (w - 38) // 2, RH - 36, 38, 14, px(30, 88, 150), INK, word, px(250, 250, 240))


def bar_shop(im, x0, w, top, seed):
    """노가리 골목 선술집: 어두운 널벽 아래층, 네온 간판, 문발, 백열 전구줄."""
    tile_wall(im, x0, top + 3, w, 30, 3, seed)
    parapet(im, x0, x0 + w, top)
    window(im, x0 + w - 24, top + 9, 14, 9, lit=True)
    ac_unit(im, x0 + 34, top + 12)
    gy = 38  # 아래층 시작
    im.rect(x0, gy, w, RH - gy, px(70, 44, 36))  # 널벽
    for yy in range(gy, RH, 4):
        im.rect(x0, yy, w, 1, px(48, 30, 26))
    im.rect(x0, gy, w, 2, INK)
    im.rect(x0 + 4, gy + 14, 26, 12, INK)  # 유리 미닫이
    im.rect(x0 + 5, gy + 15, 24, 10, px(92, 64, 40))
    im.rect(x0 + 16, gy + 15, 1, 10, INK)
    LIGHT_ON.append(("door", x0 + 17, gy + 20, (24, 10, (255, 190, 110))))
    for k in range(5):  # 문발(천 조각)
        im.rect(x0 + 40 + k * 7, gy + 8, 6, 17, px(204, 62, 56) if k % 2 == 0 else px(236, 226, 206))
        im.rect(x0 + 40 + k * 7, gy + 8, 6, 1, INK)
    neon_sign(im, x0 + 3, 6, "노가리", (255, 96, 120), vertical=True)  # 세로 네온(전광판 116x36 은 x362 부터라 이 자리는 가려지지 않는다)
    for k in range(9):  # 백열 전구줄
        bx = x0 + 3 + k * 9
        im.rect(bx, gy + 3 + (k % 2), 2, 2, px(255, 226, 140))
        LIGHT_ON.append(("bulb", bx + 1, gy + 4 + (k % 2), (2, 2)))
    wire(im, x0 + 2, gy + 2, x0 + w - 2, gy + 2, 3)


def sky_row(sky):
    """하늘(위 16칸) + 지붕 선 틈으로 보이는 먼 건물. 전체를 어둡게 눌러 골목 느낌을 낸다."""
    im = Img(RW, RH, px(0, 0, 0))
    im.blit(sky, 0, 0)
    for y in range(0, 16):
        for x in range(RW):
            c = im.p[y][x]
            im.put(x, y, (int(c[0] * 0.8), int(c[1] * 0.82), min(255, int(c[2] * 0.9)), 255))
    return im


def build_row():
    im = sky_row(Img.load(SKY))
    pl_tool = Img.load(RAW / "raw_facade_tools_try1.png")
    pl_light = Img.load(RAW / "raw_facade_light_try1.png")
    LIGHT_ON.clear()
    # 위 y(지붕 선)와 외벽은 건물마다 조금씩 다르다(낡은 골목의 들쭉날쭉한 높이)
    print_shop(im, 0, 76, 7, 0, SHUT_GRAY, 11)
    # 공구상가: PixelLab 외벽(160x48) 왼쪽 76칸 + 위에 타일 윗단
    im.blit(pl_tool.crop(0, 0, 76, 48), 76, 16)
    tool_top(im, 76, 76, 9, 3, 23)
    plate(im, 82, 32, 28, 14, px(244, 214, 80), INK, "공구", px(30, 40, 90))
    hall_shop(im, 152, 88, 6, 1, SHUT_GREEN, 31, "조명")
    hall_shop(im, 240, 88, 9, 2, SHUT_BLUE, 47, "인쇄")
    bar_shop(im, 328, 80, 7, 53)
    # 조명가게: PixelLab 외벽 오른쪽 72칸 + 윗단
    tile_wall(im, 408, 16, 72, 48, 1, 66)  # PixelLab 그림의 투명한 곳 뒤에 깔 벽
    im.blit(pl_light.crop(88, 0, 72, 48), 408, 16)
    tile_wall(im, 408, 12, 72, 7, 0, 67)
    parapet(im, 408, 480, 8)
    tile_wall(im, 408, 11, 72, 6, 1, 68)
    plate(im, 412, 40, 28, 14, px(26, 22, 34), INK, "조명", px(255, 214, 110))
    LIGHT_ON.append(("neon", 426, 47, (28, 14, (255, 190, 90))))
    # 건물 사이 틈의 전선 (왼쪽 → 오른쪽으로 늘어진다)
    for x0, y0, x1, y1, sag in [(0, 5, 120, 9, 6), (60, 14, 200, 8, 7), (180, 7, 330, 12, 8), (300, 10, 440, 6, 6), (400, 18, 480, 12, 5), (0, 22, 90, 26, 5), (330, 20, 470, 24, 6)]:
        wire(im, x0, y0, x1, y1, sag)
    return im


# ---------------------------------------------------------------- 밤 불빛(더하기 합성용 RGBA, 이름판 슬롯은 마스크)
GLOW_GAIN = 2.2


def glow_image():
    sx0, sy0, sw, sh = A.PLACE_SIGN_RECT
    acc = [[[0.0, 0.0, 0.0, 0.0] for _ in range(RW)] for _ in range(RH)]

    def hits_slot(cx, cy, r):
        return cx + r > sx0 and cx - r < sx0 + sw and cy - r < sy0 + sh

    def add(cx, cy, r, col, a):
        if hits_slot(cx, cy, r):
            return
        for y in range(max(0, cy - r), min(RH, cy + r + 1)):
            for x in range(max(0, cx - r), min(RW, cx + r + 1)):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if d <= r:
                    k = a * (1 - d / r) ** 1.6
                    o = acc[y][x]
                    o[0] += col[0] * k; o[1] += col[1] * k; o[2] += col[2] * k; o[3] += k

    for kind, cx, cy, extra in LIGHT_ON:
        if kind == "win":
            add(cx, cy, 9, (255, 200, 120), 0.8)
        elif kind == "neon":
            add(cx, cy, 20, extra[2], 0.8)
        elif kind == "door":
            add(cx, cy, 15, extra[2], 0.8)
        elif kind == "bulb":
            add(cx, cy, 7, (255, 214, 130), 0.9)
    out = Img(RW, RH)
    for y in range(RH):
        for x in range(RW):
            r, g, b, k = acc[y][x]
            if k > 0.004:
                out.p[y][x] = (int(r / k), int(g / k), int(b / k), int(min(1.0, k * GLOW_GAIN) * 255))
    # 켜진 창·네온 글자 속은 더 밝게
    for kind, cx, cy, extra in LIGHT_ON:
        if hits_slot(cx, cy, 9):
            continue
        if kind == "win":
            w, h = extra
            for yy in range(cy - h // 2 + 1, cy + h // 2):
                for xx in range(cx - w // 2 + 1, cx + w // 2):
                    out.put(xx, yy, (255, 226, 150, 150))
        elif kind == "bulb" and extra[0] <= 3:
            out.put(cx, cy, (255, 240, 190, 255))
    return out


# ---------------------------------------------------------------- 소품(코드)
RED, RED_HI, RED_LO = (206, 56, 50), (236, 96, 84), (150, 38, 38)


def table_set():
    """64x32: 위 16칸 = 긴 플라스틱 테이블(술병·안주·가스버너) + 전구, 아래 16칸 = 빨간 플라스틱 의자 4개(앉는 줄)."""
    im = Img(64, 32)
    im.rect(2, 4, 60, 9, OUTLINE)  # 상판
    im.rect(3, 5, 58, 6, px(226, 232, 238))
    im.rect(3, 5, 58, 1, px(250, 252, 252))
    im.rect(3, 11, 58, 1, px(150, 160, 172))
    for x in (6, 28, 54):  # 다리
        im.rect(x, 13, 2, 3, OUTLINE)
    for k, x in enumerate((8, 15, 40, 47, 21)):  # 병(초록·갈색)
        c = ((62, 132, 76), (60, 130, 72), (130, 84, 48), (62, 132, 76), (130, 84, 48))[k]
        im.rect(x, 0, 3, 8, OUTLINE)
        im.rect(x + 1, 1, 1, 6, px(*c))
        im.rect(x, 7, 3, 1, px(*c))
    im.rect(32, 0, 1, 1, OUTLINE)  # 전구(백열등) 선
    im.rect(31, 1, 3, 3, OUTLINE)
    im.rect(32, 2, 1, 1, px(255, 238, 170))
    im.rect(29, 4, 8, 5, OUTLINE)  # 안주 접시(노가리·땅콩)
    im.rect(30, 5, 6, 3, px(232, 190, 110))
    im.rect(50, 3, 8, 6, OUTLINE)  # 가스버너 냄비
    im.rect(51, 4, 6, 4, px(190, 70, 52))
    for i in range(4):  # 의자: 둥근 좌판 + 다리
        cx = i * 16 + 8
        im.rect(cx - 6, 20, 12, 5, OUTLINE)
        im.rect(cx - 5, 21, 10, 3, px(*RED))
        im.rect(cx - 5, 21, 10, 1, px(*RED_HI))
        im.rect(cx - 5, 24, 10, 1, px(*RED_LO))
        for lx in (cx - 5, cx + 4):
            im.rect(lx, 25, 1, 6, OUTLINE)
    return im


EUL_BULB = (32, 2)  # table_set 안 전구 위치(밤 번짐을 붙일 자리)


def crates_pile():
    """32x32: 맥주 박스 더미 2줄(병 목이 위로 보인다)."""
    im = Img(32, 32)
    palette = [((112, 92, 70), (84, 66, 48)), ((50, 100, 70), (34, 72, 50)), ((150, 108, 56), (110, 78, 40))]
    for row, (y, n) in enumerate([(23, 2), (14, 2), (5, 1)]):
        for i in range(n):
            x = 1 + i * 15 + (7 if n == 1 else 0) + (row % 2)
            face, lo = palette[(row + i) % 3]
            im.rect(x, y, 14, 9, OUTLINE)
            im.rect(x + 1, y + 1, 12, 7, px(*face))
            im.rect(x + 1, y + 4, 12, 1, px(*lo))
            for bx in range(x + 2, x + 12, 3):
                im.rect(bx, y - 2, 2, 3, px(*[(60, 130, 74), (126, 80, 46)][(bx + row) % 2]))
                im.put(bx, y - 3, OUTLINE)
    return im


def eul_props():
    return {"eul_table": table_set(), "eul_crates": crates_pile()}


# ---------------------------------------------------------------- 배치 (이름, 왼쪽 위 칸 x, y, 가로 칸, 세로 칸, 막을 밑동 행 수)
# 변형 3 은 기존 골목 소품(전봇대·화분·가로등·좌판 수레)을 쓰고, 벤치 자리에 포장마차 테이블 세트(앉을 수 있다)를 둔다.
EUL_LAYOUT = (
    A.LAMPS + [("alley_pot_row", 7, 9, 2, 1, 1), ("alley_pot", 18, 9, 1, 1, 1), ("alley_pole", 19, 5, 1, 4, 1)] + A.RIGHT_STREET
    + [("alley_pole", 28, 14, 1, 4, 1), ("streetlight", 2, 16, 1, 2, 1), ("streetlight", 27, 17, 1, 2, 1), ("alley_pot_row", 21, 17, 2, 1, 1)]
    + [("eul_table", 14, 8, 4, 2, 1), ("eul_table", 20, 13, 4, 2, 1)]
    + [("alley_pole", 5, 6, 1, 4, 1), ("eul_crates", 1, 8, 2, 2, 1), ("alley_cart", 21, 8, 3, 2, 1), ("eul_crates", 24, 8, 2, 2, 1), ("trash_bin", 26, 11, 1, 1, 1),
       ("eul_crates", 1, 13, 2, 2, 1), ("alley_pot_row", 5, 14, 2, 1, 1), ("bike_rack", 10, 16, 2, 1, 1), ("alley_stool", 4, 15, 1, 1, 1), ("eul_crates", 25, 16, 2, 2, 1)]
)


def decor_items():
    return [("alley_row_v%d" % VARIANT, 0, 0, 30, 4, 4), ("alley_foot_strip", 0, 4, 30, 1, 0), ("alley_walls", 0, 4, 30, 16, 0)] + EUL_LAYOUT


def night_ts():
    return (
        "// 자동 생성: tools/build_euljiro.py (T70). 직접 고치지 않는다.\n"
        "// decor/eul_table.png(64x32) 안 백열 전구 중심. todFx 가 밤 번짐을 여기에 붙인다.\n"
        f"export const EUL_TABLE_BULB = {{ x: {EUL_BULB[0]}, y: {EUL_BULB[1]} }} as const;\n"
    )


def main():
    (ASSETS / "decor").mkdir(parents=True, exist_ok=True)
    (ASSETS / "maps").mkdir(parents=True, exist_ok=True)
    items = decor_items()
    A.check_layout(VARIANT, items)
    row = build_row()
    row.save(ASSETS / "decor" / f"alley_row_v{VARIANT}.png")
    glow_image().save(ASSETS / "decor" / f"alley_glow_v{VARIANT}.png")
    for name, im in eul_props().items():
        im.save(ASSETS / "decor" / f"{name}.png")
    (ASSETS / "maps" / f"alley_market_v{VARIANT}.json").write_text(json.dumps(A.build_map(VARIANT, items), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "client" / "src" / "game" / "eulNight.ts").write_text(night_ts(), encoding="utf-8")
    print(f"euljiro (alley_market v{VARIANT}) assets written to {ASSETS}")


if __name__ == "__main__":
    main()

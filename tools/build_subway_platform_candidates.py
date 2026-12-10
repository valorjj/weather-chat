#!/usr/bin/env python3
"""R17: 지하 승강장 `subway_platform`(30x20, ADR-120) 후보 조립 — 전부 코드로 그린다(표준 라이브러리만, 결정적 출력).
위쪽 벽(스크린도어 줄·행선 전광판·노선색 띠), 바닥(석재 타일·점자블록·안전선·승차 위치), 좌우·아래 벽, 기둥 4(출입구 안내판), 재사용 벤치·자판기·쓰레기통을 한 장면으로 만든다.
게임 에셋·맵 JSON·클라이언트·서버는 읽기만 하고 쓰지 않는다.

노선색 방식(색 키 마스크): 원본 그림은 노선색 자리를 마젠타 키 3색(M0 기본 / M1 어둡게 / M2 밝게)으로만 칠한다.
`recolor(img, (r,g,b))`가 키 3색을 노선색의 3단계 음영으로 바꾼다(정확 일치만 바꿈, 반투명 가장자리 없음). 2·4·9호선 목업이 같은 원본에서 나온다.

실행: python3 tools/build_subway_platform_candidates.py
입력: tools/third_party/pixellab_city/{bench_long,vending,trash_bin}.png,
      tools/third_party/subway_platform_candidates/_ref_plate_*.png·_ref_pillar_name_*.png (브라우저 캔버스로 그린 이름판·기둥 글자, tools/build_subway_platform_signs.py)
출력: tools/third_party/subway_platform_candidates/ 안의 _base_keyed.png(480x320 색 키 원본), _mock_*.png(3배)·_mock_*_1x.png, pillar_keyed.png, led_housing.png, layout.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_alley_market_candidates import FONT, OUTLINE, Img, hsh, load_city, text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "subway_platform_candidates"

W, H = 480, 320
# 노선색 키(원본에서 노선 자리에만 쓰는 마젠타 계열 3색)
M0 = (255, 0, 255, 255)
M1 = (200, 0, 200, 255)
M2 = (255, 150, 255, 255)
# 클라이언트 placeSign.ts LINE_STYLES 와 같은 색 값(공식 표기 대조 전)
LINES = {"2": (0, 168, 77), "4": (0, 165, 222), "9": (189, 176, 146)}

WHITE = (246, 248, 250, 255)
STEEL = (150, 158, 172, 255)
STEEL_L = (198, 206, 218, 255)
STEEL_D = (96, 104, 120, 255)
STEEL_DD = (62, 68, 84, 255)
YELLOW = (236, 196, 40, 255)
YELLOW_L = (250, 224, 96, 255)
YELLOW_D = (184, 144, 24, 255)
AMBER = (255, 170, 40, 255)

# 글자 3x5 보충(EXIT 표지)
FONT.update({"E": "111100110100111", "X": "101101010101101", "I": "111010010010111", "T": "111010010010010"})


def shade(rgb, k):
    return tuple(max(0, min(255, int(v * k))) for v in rgb[:3]) + (255,)


def lighten(rgb, k):
    return tuple(int(v + (255 - v) * k) for v in rgb[:3]) + (255,)


def recolor(im, rgb):
    """키 3색 → 노선색 3음영. 정확히 일치하는 픽셀만 바꾼다."""
    m = {M0: tuple(rgb) + (255,), M1: shade(rgb, 0.7), M2: lighten(rgb, 0.45)}
    out = Img(im.w, im.h)
    out.p = [[m.get(c, c) for c in row] for row in im.p]
    return out


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


def tint_rect(im, x, y, w, h, col, t):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            if 0 <= xx < im.w and 0 <= yy < im.h and im.p[yy][xx][3] and im.p[yy][xx] not in (M0, M1, M2):
                im.p[yy][xx] = mix(im.p[yy][xx], col, t)


# ---------------------------------------------------------------- 위쪽: 천장·노선색 띠·스크린도어 줄
UNIT = 48          # 스크린도어 한 칸(문 2짝 + 틀)
DOOR_Y0, DOOR_Y1 = 26, 58
TRAIN_END = 300    # 열차는 이 x까지(오른쪽은 어두운 터널)


def tunnel_px(x, y):
    """어두운 터널 한 점(리브·레일·멀리 보이는 등·신호)."""
    c = (18, 22, 36) if y < 20 else (12, 14, 24)
    if x % 24 < 3:
        c = (30, 36, 54) if y < 20 else (20, 24, 36)
    if y == 28:
        c = (58, 64, 80)
    elif y == 29:
        c = (36, 40, 54)
    if 331 <= x < 335 and 8 <= y < 12:
        c = (255, 230, 150) if 332 <= x < 334 and 9 <= y < 11 else (120, 100, 60)
    if y in (12, 13) and x in (420, 421):
        c = (220, 60, 60)
    if y in (12, 13) and x in (432, 433):
        c = (60, 200, 110)
    if y == 9 and 406 <= x < 409:
        c = (70, 78, 98)
    return c + (255,)


def train_b_cars():
    """PixelLab 열차 옆면(raw_train_side_try1.png, 96x48)에서 몸통 87x32를 잘라 줄무늬(분홍 3색)를 노선색 키 M0로 바꾼 것. 없으면 None."""
    raw = load_opt("raw_train_side_try1.png")
    if raw is None:
        return None
    car = raw.crop(5, 7, 87, 32)
    for y in range(car.h):
        for x in range(car.w):
            r, g, b, a = car.p[y][x]
            if a and r >= 240 and g <= 10 and 90 <= b <= 125:
                car.p[y][x] = M0
    return car


def back_layer(variant="code"):
    """유리 뒤에 비치는 것(480x32): 왼쪽 열차 옆면(variant=code 코드 / pixellab PixelLab 대안) + 오른쪽 어두운 터널."""
    b = Img(W, DOOR_Y1 - DOOR_Y0)
    for y in range(b.h):
        for x in range(W):
            b.put(x, y, tunnel_px(x, y))
    car = train_b_cars() if variant == "pixellab" else None
    if car is not None:
        for k in range(4):
            b.blit(car, -40 + k * 89, 0)
        for y in range(b.h):  # 열차 뒤쪽(오른쪽)은 터널로 되돌린다
            for x in range(TRAIN_END, W):
                b.p[y][x] = tunnel_px(x, y)
        b.rect(TRAIN_END - 2, 0, 2, 29, (58, 64, 80, 255))
        return b
    # 열차(x < TRAIN_END)
    for x in range(0, TRAIN_END):
        for y in range(b.h):
            if y < 3:
                c = (124, 132, 148)
            elif y < 22:
                c = (236, 240, 246) if y < 18 else (222, 227, 236)
            elif y < 26:
                continue  # 노선색 줄(아래에서)
            elif y < 29:
                c = (196, 204, 216)
            else:
                c = (70, 78, 94)
            b.put(x, y, c + (255,))
    for y, key in ((22, M2), (23, M0), (24, M0), (25, M1)):
        b.rect(0, y, TRAIN_END, 1, key)
    for u in range(0, TRAIN_END // UNIT + 1):
        u0 = u * UNIT
        if u0 + 4 >= TRAIN_END:
            break
        if u % 2 == 0:  # 열차 문 2짝
            for dx in (6, 26):
                x = u0 + dx
                b.rect(x, 3, 16, 19, (176, 184, 200, 255))
                b.rect(x + 1, 4, 14, 17, (206, 212, 224, 255))
                b.rect(x + 3, 6, 10, 11, (50, 70, 108, 255))
                b.rect(x + 4, 7, 2, 9, (96, 126, 168, 255))
                b.rect(x, 3, 16, 1, (130, 138, 154, 255))
            b.rect(u0 + 22, 3, 4, 19, (92, 100, 116, 255))
        else:  # 창 2개 + 좌석 머리받이
            for dx in (4, 26):
                x = u0 + dx
                b.rect(x, 5, 18, 13, (130, 138, 154, 255))
                b.rect(x + 1, 6, 16, 11, (50, 70, 108, 255))
                b.rect(x + 2, 7, 3, 9, (96, 126, 168, 255))
                for k in range(3):
                    b.rect(x + 3 + k * 5, 13, 4, 4, (52, 100, 172, 255))
    b.rect(TRAIN_END - 2, 0, 2, 29, (58, 64, 80, 255))  # 차량 끝
    return b


def wall_top(back):
    """위쪽 벽(480x62): 천장·형광등·노선색 띠·행선 전광판 줄·스크린도어·발밑 판."""
    im = Img(W, 62)
    for y in range(12):  # 천장
        im.rect(0, y, W, 1, mix((28, 34, 54), (46, 56, 84), y / 11))
    for u in range(10):
        ucx = u * UNIT + UNIT // 2
        im.rect(u * UNIT, 0, 2, 12, (24, 28, 44, 255))  # 보
        im.rect(ucx - 13, 4, 26, 1, (140, 164, 204, 255))
        im.rect(ucx - 12, 5, 24, 2, (246, 250, 255, 255))
        im.rect(ucx - 13, 7, 26, 1, (140, 164, 204, 255))
        im.rect(ucx - 14, 5, 1, 2, (110, 134, 176, 255))
        im.rect(ucx + 13, 5, 1, 2, (110, 134, 176, 255))
    for y, key in ((12, M2), (13, M0), (14, M0), (15, M1)):  # 노선색 띠
        im.rect(0, y, W, 1, key)
    im.rect(0, 16, W, 10, STEEL)  # 행선 전광판 줄
    im.rect(0, 16, W, 1, STEEL_L)
    im.rect(0, 25, W, 1, STEEL_D)
    for u in range(10):
        ucx = u * UNIT + UNIT // 2
        im.rect(ucx - 13, 18, 26, 7, OUTLINE)
        im.rect(ucx - 12, 19, 24, 5, (12, 14, 22, 255))
        for k in range(5):  # 주황 도트(실제 행선 글자는 클라이언트 몫)
            im.rect(ucx - 10 + k * 4, 21, 2, 1, AMBER)
        im.rect(ucx - 17, 20, 3, 3, M0)
        im.rect(ucx + 14, 20, 3, 3, M0)
    im.blit(back, 0, DOOR_Y0)  # 유리 뒤 풍경
    for u in range(10):
        u0 = u * UNIT
        for px in (u0 + 4, u0 + 24):
            pw = 20
            for y in range(DOOR_Y0 + 2, DOOR_Y1 - 2):  # 유리 색조 + 대각 하이라이트
                for x in range(px + 1, px + pw - 1):
                    if im.p[y][x] in (M0, M1, M2):
                        continue  # 노선색 키는 유리 색조를 안 씌운다(recolor가 정확 일치만 바꾸므로)
                    c = mix(im.p[y][x], (150, 190, 220), 0.12)
                    if (x - y) % 16 in (0, 1):
                        c = tuple(min(255, v + 26) for v in c[:3]) + (255,)
                    im.put(x, y, c)
            im.rect(px, DOOR_Y0 + 1, pw, 1, STEEL_D)
            im.rect(px, DOOR_Y1 - 2, pw, 1, STEEL_D)
            im.rect(px, DOOR_Y0 + 1, 1, DOOR_Y1 - DOOR_Y0 - 2, STEEL_D)
            im.rect(px + pw - 1, DOOR_Y0 + 1, 1, DOOR_Y1 - DOOR_Y0 - 2, STEEL_D)
        im.rect(u0 + 23, DOOR_Y0 + 1, 2, DOOR_Y1 - DOOR_Y0 - 2, STEEL_DD)  # 문 가운데 틈
        im.rect(u0 + 21, 40, 1, 6, STEEL_L)
        im.rect(u0 + 26, 40, 1, 6, STEEL_L)
        im.rect(u0 + 22, 28, 4, 1, AMBER)  # 문 열림 표시등
        im.rect(u0, DOOR_Y0, 4, DOOR_Y1 - DOOR_Y0, STEEL)  # 칸 사이 고정 기둥
        im.rect(u0, DOOR_Y0, 1, DOOR_Y1 - DOOR_Y0, STEEL_L)
        im.rect(u0 + 44, DOOR_Y0, 4, DOOR_Y1 - DOOR_Y0, STEEL)
        im.rect(u0 + 47, DOOR_Y0, 1, DOOR_Y1 - DOOR_Y0, STEEL_D)
    im.rect(0, DOOR_Y0, W, 1, STEEL_L)
    im.rect(0, DOOR_Y0 + 1, W, 1, STEEL_D)
    im.rect(0, DOOR_Y1, W, 1, STEEL_L)  # 발밑 판
    im.rect(0, DOOR_Y1 + 1, W, 3, STEEL_D)
    im.rect(0, DOOR_Y1 + 4, W, 1, STEEL_DD)
    return im


def led_housing():
    """전광판(기온) 슬롯 362,2,116x36의 바깥틀: 천장에서 내려온 LED 안내판 상자(120x42, 360,0에 얹음). 슬롯 면은 어둡게 두고 글자·발광은 클라이언트가 칠한다."""
    im = Img(120, 42)
    im.rect(0, 0, 120, 40, OUTLINE)
    im.rect(1, 1, 118, 38, STEEL)
    im.rect(1, 1, 118, 1, STEEL_L)
    im.rect(1, 38, 118, 1, STEEL_D)
    im.rect(2, 2, 116, 36, (10, 12, 20, 255))
    for y in range(3, 37, 2):
        im.rect(2, y, 116, 1, (14, 17, 27, 255))
    im.rect(2, 2, 116, 1, (34, 38, 54, 255))
    im.rect(0, 40, 120, 2, (0, 0, 0, 60))
    for x in (10, 106):
        im.rect(x, 0, 2, 2, STEEL_DD)  # 매다는 봉
    return im


# ---------------------------------------------------------------- 바닥·좌우·아래 벽
def floor_pixel(x, y):
    r = y // 16
    off = (r % 2) * 16
    v = hsh((x + off) // 32, r) % 3
    base = [(224, 220, 208), (218, 214, 202), (228, 224, 212)][v]
    if y % 16 == 15 or (x + off) % 32 == 31:
        base = (198, 193, 180)
    elif y % 16 == 0 or (x + off) % 32 == 0:
        base = (234, 231, 222)
    elif hsh(x, y) % 53 == 0:
        base = (206, 201, 188)
    return base + (255,)


def wall_tile_pixel(x, y):
    """연한 청회색 사각 타일 8x8(역 벽 타일 느낌)."""
    gx, gy = x % 8, y % 8
    if gx == 7 or gy == 7:
        return (138, 166, 178, 255)
    c = [(184, 212, 220), (176, 206, 216), (190, 218, 224)][hsh(x // 8, y // 8) % 3]
    if gx == 0 or gy == 0:
        c = tuple(min(255, a + 14) for a in c)
    return c + (255,)


def build_floor():
    im = Img(W, H, (0, 0, 0, 255))
    for y in range(58, 304):
        for x in range(W):
            im.put(x, y, floor_pixel(x, y))
    return im


def tactile_and_line(im):
    im.rect(0, 60, W, 6, YELLOW)  # 노란 점자블록 줄 y60~66
    im.rect(0, 60, W, 1, YELLOW_L)
    im.rect(0, 65, W, 1, YELLOW_D)
    for x in range(1, W, 4):
        for y in (61, 63):
            im.rect(x, y, 2, 1, YELLOW_L)
            im.rect(x, y + 1, 2, 1, YELLOW_D)
    im.rect(0, 67, W, 1, M2)  # 노선색 안전선 y67~70(마스크 색 키)
    im.rect(0, 68, W, 2, M0)
    im.rect(0, 70, W, 1, M1)
    for yy in (258, 270, 282):  # 출구 방향 안내 화살표(바닥, 노선색 ▼)
        for k in range(4):
            im.rect(236 + k, yy + k, 9 - 2 * k, 1, M0)
    for u in range(10):  # 승차 위치 표시(문짝마다 ▲, 노선색)
        for cx in (u * UNIT + 14, u * UNIT + 34):
            if cx - 3 < 14 or cx + 4 > 466:
                continue  # 좌우 벽에 걸리는 표시는 생략
            for k in range(4):
                im.rect(cx - 3 + k, 75 - k, 7 - 2 * k, 1, M0)
            im.rect(cx - 3, 76, 7, 1, M1)


def side_and_bottom_walls(im):
    for x0, x1, edge, sh in ((0, 14, 13, (14, 16)), (466, 480, 466, (464, 466))):
        for y in range(60, 302):
            for x in range(x0, x1):
                im.put(x, y, wall_tile_pixel(x, y))
        im.rect(edge, 60, 1, 242, OUTLINE)
        tint_rect(im, sh[0], 60, sh[1] - sh[0], 242, (60, 56, 70), 0.30)
        im.rect(x0, 150, x1 - x0, 1, M2)
        im.rect(x0, 151, x1 - x0, 3, M0)
        im.rect(x0, 154, x1 - x0, 1, M1)
    im.rect(0, 300, W, 1, OUTLINE)  # 아래 벽: 윗면 턱 + 타일 벽면 + 노선색 줄 + 걸레받이
    im.rect(0, 301, W, 3, (214, 218, 226, 255))
    im.rect(0, 301, W, 1, (240, 242, 248, 255))
    im.rect(0, 304, W, 1, OUTLINE)
    for y in range(305, H):
        for x in range(W):
            im.put(x, y, wall_tile_pixel(x, y))
    tint_rect(im, 0, 305, W, 3, (50, 48, 64), 0.25)
    im.rect(0, 309, W, 1, M2)
    im.rect(0, 310, W, 3, M0)
    im.rect(0, 313, W, 1, M1)
    im.rect(0, 316, W, 4, (120, 132, 148, 255))
    im.rect(0, 316, W, 1, STEEL_L)
    # 출구 방향 표지(초록, 가운데). 'EXIT' + 아래쪽 화살표
    sx, sy = 212, 305
    im.rect(sx, sy, 56, 11, OUTLINE)
    im.rect(sx + 1, sy + 1, 54, 9, (236, 244, 240, 255))
    im.rect(sx + 2, sy + 2, 52, 7, (22, 136, 82, 255))
    text(im, "EXIT", sx + 10, sy + 3, (246, 250, 248, 255))
    ax = sx + 40  # 아래 화살표
    im.rect(ax + 2, sy + 2, 1, 4, (246, 250, 248, 255))
    im.rect(ax, sy + 4, 5, 1, (246, 250, 248, 255))
    im.rect(ax + 1, sy + 5, 3, 1, (246, 250, 248, 255))
    im.rect(ax + 2, sy + 6, 1, 1, (246, 250, 248, 255))


# ---------------------------------------------------------------- 기둥(출입구·노선 안내판, 5.png 느낌)
PILLAR_W, PILLAR_H = 16, 96
TRAIN_GLYPH = ["00111100", "01111110", "01000010", "01000010", "01111110", "01011010", "00100100"]


def pillar(name_img=None, chip_label="2"):
    """16x96 기둥. 몸통은 밝은 석재, 위 노선색 띠, 안내판 12x69(짙은 회청색): 노란 열차 칸 아이콘·출입구 번호·세로 역명(12px 글자 ≤3자, 브라우저 캔버스로 그림)·노선 원. 밑동 16x16(y80~96)이 충돌 칸."""
    im = Img(PILLAR_W, PILLAR_H)
    im.rect(0, 0, 16, 80, OUTLINE)
    im.rect(1, 0, 14, 80, (206, 210, 218, 255))
    im.rect(1, 0, 1, 80, (232, 236, 242, 255))
    im.rect(13, 0, 2, 80, (166, 172, 184, 255))
    im.rect(1, 0, 14, 3, (60, 66, 84, 255))
    for y, key in ((3, M2), (4, M0), (5, M0), (6, M1)):
        im.rect(1, y, 14, 1, key)
    fx, fy, fw, fh = 2, 9, 12, 69
    im.rect(fx - 1, fy - 1, fw + 2, fh + 2, OUTLINE)
    im.rect(fx, fy, fw, fh, (84, 92, 96, 255))
    im.rect(fx + fw - 2, fy, 2, fh, (68, 76, 80, 255))
    im.rect(fx + 1, fy + 1, 10, 9, YELLOW)
    for yy, row in enumerate(TRAIN_GLYPH):
        for xx, v in enumerate(row):
            if v == "1":
                im.put(fx + 2 + xx, fy + 2 + yy, (60, 56, 40, 255))
    text(im, "1", fx + 4, fy + 12, YELLOW)
    im.rect(fx + 2, fy + 18, 8, 1, YELLOW_D)
    if name_img is not None:
        im.blit(name_img, fx, fy + 20)
    cy = fy + 57
    for yy, (x0, w) in enumerate(((3, 4), (2, 6), (1, 8), (1, 8), (0, 10), (0, 10), (1, 8), (1, 8), (2, 6), (3, 4))):
        im.rect(fx + 1 + x0, cy + yy, w, 1, M0)
    if chip_label in FONT:
        text(im, chip_label, fx + 5, cy + 2, WHITE)
    im.rect(0, 80, 16, 16, OUTLINE)  # 밑동
    im.rect(1, 80, 14, 14, (178, 184, 196, 255))
    im.rect(1, 80, 14, 2, (222, 226, 234, 255))
    im.rect(13, 82, 2, 12, (140, 146, 160, 255))
    im.rect(0, 94, 16, 2, (0, 0, 0, 70))
    return im


# ---------------------------------------------------------------- 조립
def load_opt(name):
    p = OUT / name
    return Img.load(p) if p.exists() else None


def build_scene(train="code", station="역삼", chip="2"):
    sc = Img(W, H, (0, 0, 0, 255))
    sc.blit(build_floor(), 0, 0)
    sc.blit(wall_top(back_layer(train)), 0, 0)
    tactile_and_line(sc)
    side_and_bottom_walls(sc)
    pil = pillar(load_opt(f"_ref_pillar_name_{station}.png"), chip)
    bench, vend, trash = load_city("bench_long"), load_city("vending"), load_city("trash_bin")
    objs, layout = [], []

    def put(name, im, x, y, note):
        objs.append((y + im.h, im, x, y))
        layout.append({"name": name, "x": x, "y": y, "w": im.w, "h": im.h, "depth_y": y + im.h, "note": note})

    for x, base_y in ((96, 176), (192, 176), (272, 176), (368, 176)):  # 기둥 4: 밑동 y(맵 칸 1개) = base_y
        put("pillar", pil, x, base_y + 16 - PILLAR_H, f"기둥+출입구·노선 안내판. 막는 칸은 밑동 1칸 ({x},{base_y})")
    put("bench", bench, 128, 240, "벤치(앉기, 앞 칸 y256 비움)")
    put("bench", bench, 288, 240, "벤치(앉기, 앞 칸 y256 비움)")
    put("vending", vend, 448, 112, "자판기 1(재사용)")
    put("trash_bin", trash, 448, 152, "쓰레기통 1(재사용)")
    full = Img(W, H)
    full.p = [r[:] for r in sc.p]
    for _, im, x, y in sorted(objs, key=lambda t: (t[0], t[2])):
        full.blit(im, x, y)
    full.blit(led_housing(), 360, 0)
    return full, pil, layout


def night(im, t=0.14, col=(14, 20, 46)):
    """밤 톤 안: 밝은 곳(형광등·표지·전광판, 밝기 ≥ 235)은 그대로 두고 나머지만 살짝 가라앉힌다."""
    out = Img(im.w, im.h)
    for y in range(im.h):
        for x in range(im.w):
            c = im.p[y][x]
            out.p[y][x] = mix(c, col, t) if c[3] and min(c[:3]) < 235 and c not in (M0, M1, M2) else c
    return out


def finish(scene, plate):
    """이름판·전광판 글자를 얹는다(목업용)."""
    if plate:
        x, y = 238 - plate.w // 2, 2  # 알약 가운데 x=238(슬롯 가운데 240, 오른쪽 띠 끝이 전광판 틀 x=360에 닿도록 2px 왼쪽)
        tint_rect(scene, x + 2, y + plate.h, plate.w - 4, 2, (30, 30, 44), 0.35)
        scene.blit(plate, x, y)
    text(scene, "26", 372, 12, AMBER, 3)
    text(scene, "C", 372 + 4 * 3 * 2 + 2, 12, AMBER, 3)
    return scene


def sheet_plates():
    """이름판 확인 시트(3배): 노선별 3장 + 최악 값 + 압축안(B, 띠는 화살표만). 벽 색 바탕에 얹는다."""
    names = [("_ref_plate_역삼_2.png", "2 역삼"), ("_ref_plate_동작_4.png", "4 동작"), ("_ref_plate_신논현_9.png", "9 신논현")]
    names += [(f"plates/{n}.png", n) for n in ("동대문역사문화공원", "서울지방병무청", "고속터미널", "4.19민주묘지", "디지털미디어시티", "가산디지털단지", "서울대벤처타운", "김포공항", "서울역")]
    names += [("plates/compact_역삼.png", "B안 역삼"), ("plates/compact_동작.png", "B안 동작")]
    imgs = [load_opt(n) for n, _ in names]
    if not all(imgs):
        return
    cols = 2
    cw, ch = 244 + 12, 50 + 10
    rows = (len(imgs) + cols - 1) // cols
    sh = Img(cols * cw + 6, rows * ch + 6, (88, 100, 120, 255))
    for i, im in enumerate(imgs):
        sh.blit(im, 6 + (i % cols) * cw + (244 - im.w) // 2, 6 + (i // cols) * ch)
    sh.scaled(3).save(OUT / "_sheet_plates.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full, pil, layout = build_scene()
    full.save(OUT / "_base_keyed.png")
    if train_b_cars() is not None:  # 열차 B안(PixelLab) 비교 목업
        fb, _, _ = build_scene("pixellab")
        finish(recolor(fb, LINES["2"]), load_opt("_ref_plate_역삼_2.png")).scaled(3).save(OUT / "_mock_subway_platform_trainB.png")
    pil.save(OUT / "pillar_keyed.png")
    led_housing().save(OUT / "led_housing.png")
    for line, station in (("2", "역삼"), ("4", "동작"), ("9", "신논현")):
        plate = load_opt(f"_ref_plate_{station}_{line}.png")
        full, pil, layout = build_scene("code", station, line)
        scene = finish(recolor(full, LINES[line]), plate)
        name = "_mock_subway_platform" if line == "2" else f"_mock_subway_platform_line{line}"
        scene.save(OUT / f"{name}_1x.png")
        scene.scaled(3).save(OUT / f"{name}.png")
        if line == "2":
            finish(recolor(night(full), LINES[line]), plate).scaled(3).save(OUT / "_mock_subway_platform_night.png")
    sheet_plates()
    (OUT / "layout.json").write_text(json.dumps({
        "map": [30, 20], "tile": 16,
        "slots_kept": {"spawn_y": 288, "board": [224, 80], "prop_stand_y": 80, "billboard": [362, 2, 116, 36], "place_sign_slot_T52": [152, 0, 176, 66], "plate_pill": [156, 2, 164, 50], "plate_total": [116, 2, 244, 50]},
        "blocked": "위 4줄(y0~63)·좌우 1열(x0~15, x464~479)·아래 1줄(y304~319), 기둥·자판기·쓰레기통은 밑동 칸만",
        "objects": layout}, ensure_ascii=False, indent=1))
    print("ok", len(layout), "objects")


if __name__ == "__main__":
    main()

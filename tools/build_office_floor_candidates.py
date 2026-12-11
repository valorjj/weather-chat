#!/usr/bin/env python3
"""T72: office_floor(빌딩 사무실 내부, 초대 전용 사내 익명방) 후보 시안 3안 — 30x20칸·16px 목업(낮·밤, 1x·2x).
가구·바닥·벽은 코드로 그리고, 통창 밖 도심 풍경만 PixelLab 2장(view_a·view_b, build_office_floor_pixellab.py)을 쓴다.
게임 에셋·게임 코드는 건드리지 않는다(후보 폴더만). 결정적 출력.

실행: python3 tools/build_office_floor_candidates.py
입력: tools/third_party/pixellab_office_floor/candidates/raw_view_{a,b}_try1.png, client/public/assets/characters/*_sit.png(앉은 모습 확인용)
출력: tools/third_party/office_floor_candidates/
      office_{a,b,c}_{day,night}_{1x,2x}.png, office_{a,b,c}_day_seated_2x.png(앉는 칸 전부 채운 모습), office_{a,b,c}_seats_2x.png(칸 표시),
      compare_all.png(낮 위·밤 아래, 세 안 나란히), layout_{a,b,c}.json(창 영역·앉는 칸·막힘·스폰)

안: A 밝은 IT 오픈오피스 / B 전통 대기업 칸막이 사무실 / C 야근 개발팀(짙은 톤).
규격: 30x20칸, 위쪽 벽 띠 y0~79(5행)에 통창, 이름판 슬롯(152,0,176,66)·전광판 슬롯(362,2,116x36) 안에는 가구를 두지 않는다(실행 때 검사).
앉는 칸은 의자·소파 칸(서쪽을 보고 앉는 `*_sit.png` 한 장뿐이라 정면(남쪽)을 보는 자세). 스폰(입구)에서 모든 앉는 칸까지 걸어갈 수 있는지 BFS로 검사한다.
실제 회사·브랜드·로고 없음.
"""
import json
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import FONT, OUTLINE, T, Img, billboard, hsh, text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "office_floor_candidates"
RAW = ROOT / "tools" / "third_party" / "pixellab_office_floor" / "candidates"
CHARS = ROOT / "client" / "public" / "assets" / "characters"
W, H, TS, WALL_H = 480, 320, 16, 80
COLS, ROWS = 30, 20
SLOTS = {"place_sign": (152, 0, 176, 66), "billboard": (362, 2, 116, 36)}
FONT.update({"O": "111101101101111", "F": "111100111100100", "I": "111010010010111", "E": "111100111100111", "-": "000000111000000"})
FONT_PATH = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
SPAWN = (14, 18)  # 입구 매트(14~15, 19) 바로 위. 스폰 후보 칸: 13~16, 18


def rgb(c):
    return tuple(c) + (255,)


def mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


# ---------------------------------------------------------------- 팔레트(안별)
PAL = {
    "a": dict(title="A 밝은 IT 오픈오피스", wall=(238, 240, 242), wall_dk=(196, 204, 214), trim=(250, 250, 250), floor=[(184, 166, 140), (172, 154, 128)], wood=True,
              floor_line=(146, 128, 104), desk_top=(250, 250, 246), desk_front=(196, 208, 222), chair=(40, 168, 156), chair_dk=(28, 120, 112), chair_lt=(96, 210, 196),
              mon=(70, 76, 90), mon_kind="single", frame=(246, 248, 250), blinds=0, sky=((126, 188, 236), (214, 236, 250)), view="a", sign=(52, 70, 96), accent=(255, 140, 90),
              sofa=(255, 128, 104), counter_top=(236, 236, 230), counter_front=(232, 236, 244)),
    "b": dict(title="B 전통 대기업 칸막이 사무실", wall=(218, 210, 194), wall_dk=(170, 160, 142), trim=(240, 234, 220), floor=[(118, 134, 154), (108, 124, 144)],
              floor_line=(100, 114, 134), desk_top=(190, 154, 110), desk_front=(150, 116, 80), chair=(62, 66, 78), chair_dk=(40, 42, 52), chair_lt=(96, 100, 114),
              mon=(204, 200, 184), mon_kind="crt", frame=(112, 92, 72), blinds=14, sky=((186, 204, 218), (228, 232, 232)), view="b", sign=(86, 70, 54), accent=(196, 70, 62),
              sofa=(100, 116, 140), counter_top=(214, 204, 184), counter_front=(168, 138, 104), part=(156, 166, 184), part_dk=(98, 108, 128)),
    "c": dict(title="C 야근 개발팀(짙은 톤)", wall=(74, 80, 104), wall_dk=(48, 52, 72), trim=(96, 102, 128), floor=[(54, 60, 84), (46, 52, 74)],
              floor_line=(40, 44, 64), desk_top=(106, 112, 130), desk_front=(72, 78, 96), chair=(40, 42, 52), chair_dk=(26, 28, 36), chair_lt=(214, 74, 74),
              mon=(34, 38, 48), mon_kind="dual", frame=(30, 34, 46), blinds=0, sky=((86, 74, 124), (244, 154, 104)), view="b", sign=(30, 34, 46), accent=(224, 92, 92),
              sofa=(88, 104, 132), counter_top=(120, 126, 142), counter_front=(78, 84, 102)),
}


# ---------------------------------------------------------------- 스프라이트(코드)
def s_chair(P):
    im = Img(16, 16)
    ch, cd, cl = rgb(P["chair"]), rgb(P["chair_dk"]), rgb(P["chair_lt"])
    im.box(3, 0, 10, 6, cd)
    im.rect(4, 1, 8, 4, ch)
    im.box(2, 6, 12, 6, ch)
    im.rect(3, 7, 10, 1, cl)
    im.rect(7, 12, 2, 2, OUTLINE)
    im.rect(3, 14, 10, 1, OUTLINE)
    for x in (3, 12):
        im.put(x, 15, OUTLINE)
    return im


def s_cell(P, acc="", left=False, right=False, mon=True, seed=0):
    """책상 한 칸 16x22(위 6px은 모니터 뒤판이 책상 위로 솟은 부분). 뒤쪽(북)에서 앉으므로 모니터는 뒷면만 보인다."""
    im = Img(16, 22)
    top, front = rgb(P["desk_top"]), rgb(P["desk_front"])
    im.rect(0, 6, 16, 16, OUTLINE)
    im.rect(left and 1 or 0, 7, 16 - (1 if left else 0) - (1 if right else 0), 7, top)
    im.rect(left and 1 or 0, 15, 16 - (1 if left else 0) - (1 if right else 0), 6, front)
    im.rect(0, 14, 16, 1, mul(front, 0.7))
    if not left:
        im.rect(0, 7, 1, 14, top if False else mul(front, 0.9))
    mc = rgb(P["mon"])
    kind = P["mon_kind"]
    if mon:
        if kind == "single":
            im.box(3, 0, 10, 9, mc)
            im.rect(4, 1, 8, 1, mul(mc, 1.5))
            im.rect(11, 7, 1, 1, (120, 230, 150, 255))
            im.rect(5, 4, 2, 2, mix(rgb(P["accent"]), (255, 255, 255, 255), 0.2))  # 스티커
            im.rect(7, 9, 2, 3, mul(mc, 0.8)); im.rect(5, 12, 6, 2, mul(mc, 0.8))
        elif kind == "crt":
            im.box(2, 0, 12, 11, mc, mul(mc, 0.45))
            for y in (3, 5, 7):
                im.rect(4, y, 8, 1, mul(mc, 0.78))
            im.rect(4, 11, 8, 3, mul(mc, 0.85))
            im.rect(3, 14, 10, 1, OUTLINE)
        else:  # dual
            for x0 in (0, 8):
                im.box(x0 + (1 if x0 == 0 else 0), 1, 7 if x0 else 7, 8, mc, (14, 16, 22, 255))
                im.rect(x0 + (2 if x0 == 0 else 1), 2, 5, 1, mul(mc, 2.2))
                im.rect(x0 + (4 if x0 == 0 else 3), 9, 2, 3, mul(mc, 0.9))
            im.rect(3, 12, 10, 2, mul(mc, 0.9))
            im.put(7, 4, (90, 220, 120, 255)); im.put(14, 4, (255, 90, 90, 255))
    if acc == "mug":
        im.box(11, 9, 3, 3, (250, 250, 250, 255)); im.put(14, 10, OUTLINE)
    elif acc == "papers":
        im.rect(8, 9, 6, 4, OUTLINE); im.rect(9, 10, 4, 2, (250, 250, 244, 255)); im.rect(10, 9, 3, 1, (240, 230, 190, 255))
    elif acc == "plant":
        im.box(10, 11, 4, 3, (200, 120, 80, 255)); im.rect(10, 7, 4, 4, (60, 170, 90, 255)); im.rect(11, 6, 2, 1, (90, 200, 110, 255))
    elif acc == "laptop":
        im.box(3, 9, 10, 4, (150, 156, 170, 255))
    elif acc == "pizza":
        im.box(2, 8, 12, 5, (240, 232, 214, 255)); im.rect(5, 10, 6, 1, (210, 80, 70, 255))
    elif acc == "cups":
        for x, y in ((3, 10), (6, 11), (10, 9)):
            im.box(x, y, 3, 3, (240, 236, 226, 255)); im.put(x + 1, y, (120, 80, 50, 255))
    elif acc == "lamp":
        im.rect(11, 6, 1, 6, (210, 210, 220, 255)); im.rect(9, 5, 4, 2, (255, 214, 120, 255)); im.rect(10, 12, 3, 1, OUTLINE)
    elif acc == "cans":
        for x in (3, 6, 10):
            im.box(x, 9, 2, 4, (60, 180, 120, 255) if hsh(x, seed) % 2 else (220, 80, 80, 255))
    return im


def s_partition(P):
    """B 칸막이: 두 칸(32px) 높이 + 윗면 띠."""
    im = Img(16, 36)
    body, dk = rgb(P["part"]), rgb(P["part_dk"])
    im.rect(4, 0, 8, 36, OUTLINE)
    im.rect(5, 5, 6, 30, body)
    im.rect(5, 1, 6, 4, mix(body, (255, 255, 255, 255), 0.45))
    im.rect(5, 5, 1, 30, mul(body, 1.12)); im.rect(10, 5, 1, 30, dk)
    for y in range(10, 34, 4):
        im.rect(6, y, 4, 1, mul(body, 0.93))
    im.rect(3, 34, 10, 2, dk)
    return im


def s_glass(P):
    im = Img(16, 30)
    fr = (210, 214, 222, 255) if P is None else (150, 156, 170, 255)
    im.rect(0, 0, 16, 30, OUTLINE)
    im.rect(0, 0, 16, 3, fr)
    im.rect(1, 3, 14, 23, (176, 214, 232, 255))
    for k in range(0, 14, 5):
        im.rect(2 + k, 4, 2, 21, (214, 238, 248, 255))
    im.rect(0, 26, 16, 4, fr); im.rect(0, 27, 16, 1, mul(fr, 1.2))
    return im


def s_plant_big(seed=0):
    im = Img(16, 32)
    im.box(3, 22, 10, 10, (190, 112, 72, 255)); im.rect(4, 23, 8, 2, (224, 150, 104, 255))
    cols = [(46, 140, 78, 255), (72, 176, 98, 255), (110, 208, 122, 255)]
    for (cx, cy, r, k) in ((8, 14, 6, 0), (4, 11, 4, 1), (12, 11, 4, 1), (8, 7, 5, 1), (7, 4, 3, 2), (11, 8, 3, 2), (5, 9, 2, 2)):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + (hsh(x, y, seed) % 3):
                    im.put(x, y, cols[k])
    im.rect(7, 18, 2, 5, (92, 64, 44, 255))
    return im


def s_plant_small():
    im = Img(16, 16)
    im.box(4, 9, 8, 7, (210, 210, 200, 255))
    for (x, y, w, h) in ((3, 2, 4, 7), (6, 0, 4, 9), (9, 3, 4, 6)):
        im.rect(x, y, w, h, (60, 170, 92, 255)); im.rect(x, y, 1, h, (100, 210, 120, 255))
    return im


def s_printer():
    im = Img(32, 30)
    im.box(3, 18, 26, 12, (200, 206, 214, 255)); im.rect(4, 19, 24, 1, (240, 244, 250, 255)); im.rect(15, 20, 1, 9, OUTLINE)  # 캐비닛
    im.box(2, 8, 28, 11, (232, 236, 242, 255)); im.rect(3, 9, 26, 2, (255, 255, 255, 255))
    im.rect(5, 13, 12, 2, (60, 66, 80, 255)); im.rect(22, 12, 5, 3, (70, 130, 190, 255)); im.put(24, 16, (120, 230, 150, 255))
    im.box(6, 2, 18, 7, (252, 252, 248, 255)); im.rect(8, 4, 12, 1, (210, 214, 220, 255))
    return im


def s_water():
    im = Img(16, 32)
    im.box(4, 0, 8, 12, (150, 206, 242, 255)); im.rect(5, 1, 2, 9, (214, 240, 252, 255)); im.rect(5, 7, 6, 4, (106, 170, 224, 255))
    im.box(3, 12, 10, 18, (236, 240, 246, 255)); im.rect(5, 16, 2, 2, (80, 150, 230, 255)); im.rect(9, 16, 2, 2, (230, 90, 80, 255))
    im.rect(5, 21, 6, 1, OUTLINE); im.rect(4, 22, 8, 5, (200, 208, 218, 255)); im.rect(3, 30, 10, 2, OUTLINE)
    return im


def s_fridge():
    im = Img(16, 32)
    im.box(1, 0, 14, 32, (222, 228, 236, 255)); im.rect(2, 1, 12, 1, (250, 252, 255, 255))
    im.rect(1, 11, 14, 1, OUTLINE); im.rect(11, 4, 1, 5, (150, 156, 170, 255)); im.rect(11, 15, 1, 8, (150, 156, 170, 255))
    return im


def s_counter(P, item=""):
    im = Img(16, 28)
    ct, cf = rgb(P["counter_top"]), rgb(P["counter_front"])
    im.rect(0, 12, 16, 16, OUTLINE)
    im.rect(0, 13, 16, 7, ct)
    im.rect(1, 20, 14, 7, cf); im.rect(7, 21, 1, 6, mul(cf, 0.7)); im.rect(5, 22, 1, 2, (150, 156, 170, 255)); im.rect(10, 22, 1, 2, (150, 156, 170, 255))
    if item == "coffee":
        im.box(3, 2, 10, 11, (50, 54, 64, 255)); im.rect(5, 4, 6, 3, (200, 80, 70, 255)); im.rect(6, 9, 4, 3, (240, 240, 244, 255)); im.put(11, 4, (120, 230, 150, 255))
    elif item == "sink":
        im.rect(1, 14, 14, 4, (170, 178, 190, 255)); im.rect(7, 6, 2, 8, (190, 196, 208, 255)); im.rect(7, 6, 5, 2, (190, 196, 208, 255))
    elif item == "micro":
        im.box(2, 4, 12, 9, (214, 218, 226, 255)); im.rect(3, 5, 7, 6, (46, 52, 66, 255)); im.rect(11, 6, 2, 5, (160, 166, 180, 255))
    elif item == "kettle":
        im.box(4, 4, 8, 9, (200, 206, 216, 255)); im.rect(5, 6, 2, 5, (244, 248, 252, 255)); im.rect(12, 6, 2, 4, OUTLINE)
    return im


def s_table(w, P, round_=False):
    im = Img(16 * w, 32)
    top = rgb(P["desk_top"]); front = rgb(P["desk_front"])
    im.rect(0, 0, 16 * w, 28, OUTLINE)
    im.rect(1, 1, 16 * w - 2, 20, top)
    im.rect(1, 21, 16 * w - 2, 6, front)
    im.rect(1, 1, 16 * w - 2, 1, mul(top, 1.06))
    for x in (2, 16 * w - 5):
        im.rect(x, 27, 3, 5, OUTLINE)
    for i in range(w):  # 노트북·컵 자리 표시
        im.box(16 * i + 4, 8, 8, 5, (60, 66, 80, 255)) if i % 2 == 0 else im.box(16 * i + 6, 9, 3, 3, (250, 250, 250, 255))
    return im


def s_sofa(n, P):
    im = Img(16 * n, 30)
    s = rgb(P["sofa"]); sd = mul(s, 0.75); sl = mul(s, 1.18)
    im.box(0, 0, 16 * n, 13, sd)
    im.rect(2, 2, 16 * n - 4, 9, s); im.rect(2, 2, 16 * n - 4, 1, sl)
    im.box(0, 11, 16 * n, 15, s)
    for i in range(1, n):
        im.rect(16 * i, 12, 1, 13, sd)
    im.rect(1, 12, 16 * n - 2, 1, sl)
    im.box(0, 8, 3, 18, sd); im.box(16 * n - 3, 8, 3, 18, sd)
    for x in (2, 16 * n - 5):
        im.rect(x, 26, 3, 4, OUTLINE)
    return im


def s_cabinet():
    im = Img(16, 32)
    im.box(1, 0, 14, 32, (170, 178, 190, 255)); im.rect(2, 1, 12, 1, (214, 220, 230, 255))
    for y in (10, 21):
        im.rect(1, y, 14, 1, OUTLINE)
    for y in (4, 15, 26):
        im.rect(6, y, 4, 2, (60, 66, 80, 255))
    return im


def s_vending(seed):
    im = Img(16, 32)
    body = [(70, 120, 200, 255), (200, 80, 80, 255)][seed % 2]
    im.box(1, 0, 14, 32, body)
    im.rect(3, 3, 8, 16, (30, 36, 46, 255))
    for r in range(4):
        for c in range(4):
            im.rect(4 + c * 2, 4 + r * 4, 1, 3, [(240, 200, 80, 255), (120, 220, 140, 255), (240, 120, 100, 255), (180, 200, 250, 255)][(r + c + seed) % 4])
    im.rect(12, 4, 2, 6, (60, 66, 80, 255)); im.rect(3, 22, 10, 6, (24, 28, 36, 255))
    return im


def s_whiteboard():
    im = Img(32, 32)
    im.box(1, 0, 30, 22, (248, 250, 252, 255), (90, 96, 110, 255))
    for (x, y, w) in ((4, 4, 14), (4, 8, 20), (4, 12, 10)):
        im.rect(x, y, w, 1, (70, 110, 190, 255))
    for (x, y, c) in ((20, 3, (255, 214, 90, 255)), (24, 8, (255, 140, 150, 255)), (20, 13, (140, 220, 160, 255)), (25, 15, (255, 214, 90, 255))):
        im.rect(x, y, 4, 4, c)
    im.rect(3, 22, 2, 10, (90, 96, 110, 255)); im.rect(27, 22, 2, 10, (90, 96, 110, 255)); im.rect(1, 31, 30, 1, OUTLINE)
    return im


def s_mat():
    im = Img(32, 16)
    im.rect(1, 3, 30, 11, OUTLINE); im.rect(2, 4, 28, 9, (86, 92, 108, 255))
    for x in range(4, 28, 4):
        im.rect(x, 5, 2, 7, (110, 116, 134, 255))
    return im


def s_small_table():
    im = Img(16, 16)
    im.box(2, 4, 12, 7, (246, 240, 228, 255)); im.rect(7, 11, 2, 4, OUTLINE); im.box(5, 5, 3, 3, (250, 250, 250, 255)); im.rect(10, 6, 3, 2, (120, 80, 50, 255))
    return im


def s_trash():
    im = Img(16, 16)
    im.box(4, 4, 8, 11, (110, 116, 130, 255)); im.rect(3, 3, 10, 2, (150, 156, 170, 255)); im.rect(6, 7, 1, 6, (150, 156, 170, 255))
    return im


def s_pizza():
    im = Img(16, 16)
    for i, y in enumerate((9, 6, 3)):
        im.box(1, y, 14, 5, (240, 230, 208, 255)); im.rect(5, y + 2, 6, 1, (210, 80, 70, 255))
    return im


# ---------------------------------------------------------------- 배치
def build_objs(key):
    """(kind, col, row, w, h, opts). 발자국(col,row,w,h)칸이 막힘(seat 는 걸어 들어갈 수 있는 앉는 칸)."""
    o = []

    def add(kind, c, r, w=1, h=1, **kw):
        o.append(dict(kind=kind, col=c, row=r, w=w, h=h, **kw))

    if key == "a":
        for r in (6, 9, 12):
            for i, c in enumerate((2, 5, 8, 11, 14)):
                add("chair", c, r, seat=True, group="desk")
                add("cell", c, r + 1, opts=dict(left=True, mon=True, acc=("mug", "plant", "papers", "laptop", "mug")[(i + r) % 5], seed=r * 7 + c))
                add("cell", c + 1, r + 1, opts=dict(right=True, mon=False, acc=("papers", "mug", "plant", "cups")[(i + r) % 4], seed=r * 5 + c))
        for i in range(4):
            add("chair", 21 + i, 7, seat=True, group="meeting")
        add("table", 21, 8, 4, 2)
        add("plant_big", 28, 6, seed=1); add("plant_big", 17, 13, seed=2); add("plant_big", 19, 8, seed=3); add("plant_big", 1, 15, seed=4)
        for c in (20, 21, 22):
            add("sofa_seat", c, 12, seat=True, group="lounge")
        add("sofa", 20, 12, 3, 1); add("small_table", 21, 14)
        add("fridge", 2, 17); add("counter", 3, 17, item="sink"); add("counter", 4, 17, item="coffee"); add("counter", 5, 17, item="kettle")
        add("counter", 6, 17, item="micro"); add("counter", 7, 17); add("water", 9, 17)
        add("printer", 25, 17, 2, 1); add("cabinet", 28, 16); add("plant_small", 24, 18); add("trash", 12, 18)
        add("mat", 14, 19, 2, 1, solid=False)
    elif key == "b":
        for r in (6, 9, 12):
            for i, c in enumerate((3, 5, 7, 9, 11)):
                add("chair", c, r, seat=True, group="desk")
                add("cell", c, r + 1, opts=dict(left=True, right=True, mon=True, acc="", seed=r * 3 + c))
            for p in (2, 4, 6, 8, 10, 12):
                add("partition", p, r, 1, 2)
        # 유리 회의실: 벽 둘레(16..22 x 6..11), 문 틈 (17,11)
        for c in range(16, 23):
            add("glass", c, 6)
            if c != 17:
                add("glass", c, 11)
        for r in (7, 8, 9, 10):
            add("glass", 16, r); add("glass", 22, r)
        for c in (18, 19, 20):
            add("chair", c, 7, seat=True, group="meeting")
        add("chair", 21, 8, seat=True, group="meeting")
        add("table", 18, 8, 3, 2)
        # 부장석(작은 유리방 24..28 x 6..10, 문 틈 (25,10))
        for r in (6, 7, 8, 9):
            add("glass", 24, r)
        for c in (24, 26, 27, 28):
            add("glass", c, 10)
        add("chair", 26, 7, seat=True, group="boss")
        add("cell", 26, 8, opts=dict(left=True, mon=True, acc="papers", seed=4)); add("cell", 27, 8, opts=dict(right=True, mon=False, acc="plant", seed=5))
        add("cabinet", 14, 9); add("cabinet", 14, 10); add("cabinet", 14, 12)
        add("plant_big", 28, 12, seed=5); add("plant_big", 1, 16, seed=6); add("plant_big", 16, 15, seed=7)
        add("printer", 2, 18, 2, 1); add("cabinet", 4, 17)
        add("water", 20, 17); add("fridge", 21, 17)
        for i, it in enumerate(("sink", "coffee", "kettle", "micro")):
            add("counter", 22 + i, 17, item=it)
        add("trash", 27, 18); add("mat", 14, 19, 2, 1, solid=False)
    else:  # c
        for r in (6, 9, 12):
            for i, c in enumerate((2, 4, 6, 8, 10)):
                add("chair", c, r, seat=True, group="desk")
            for c in range(2, 12):
                add("cell", c, r + 1, opts=dict(left=(c == 2), right=(c == 11), mon=(c % 2 == 0), seed=r * 11 + c,
                                                acc=("" if c % 2 == 0 and (c + r) % 3 else ("lamp" if c % 2 == 0 else ("pizza", "cups", "cans", "mug")[(c + r) % 4]))))
        for c in (19, 20, 21):
            add("sofa_seat", c, 7, seat=True, group="nap")
        add("sofa", 19, 7, 3, 1); add("small_table", 20, 9)
        add("vending", 24, 6, seed=0); add("vending", 25, 6, seed=1); add("whiteboard", 27, 8, 2, 1)
        add("table", 23, 12, 3, 2); add("plant_big", 28, 14, seed=9); add("plant_big", 1, 15, seed=10)
        add("fridge", 2, 17)
        for i, it in enumerate(("coffee", "coffee", "sink", "kettle")):
            add("counter", 3 + i, 17, item=it)
        add("trash", 8, 18); add("trash", 9, 18); add("pizza", 11, 18, solid=False); add("pizza", 12, 17, solid=False)
        add("printer", 26, 17, 2, 1); add("cabinet", 28, 16)
        add("mat", 14, 19, 2, 1, solid=False)
    return o


def sprite_for(ob, P, key):
    k = ob["kind"]
    if k == "chair":
        return s_chair(P)
    if k == "cell":
        return s_cell(P, **ob["opts"])
    if k == "partition":
        return s_partition(P)
    if k == "glass":
        return s_glass(P)
    if k == "plant_big":
        return s_plant_big(ob.get("seed", 0))
    if k == "plant_small":
        return s_plant_small()
    if k == "printer":
        return s_printer()
    if k == "water":
        return s_water()
    if k == "fridge":
        return s_fridge()
    if k == "counter":
        return s_counter(P, ob.get("item", ""))
    if k == "table":
        return s_table(ob["w"], P)
    if k == "sofa":
        return s_sofa(ob["w"], P)
    if k == "cabinet":
        return s_cabinet()
    if k == "vending":
        return s_vending(ob.get("seed", 0))
    if k == "whiteboard":
        return s_whiteboard()
    if k == "mat":
        return s_mat()
    if k == "small_table":
        return s_small_table()
    if k == "trash":
        return s_trash()
    if k == "pizza":
        return s_pizza()
    return None  # sofa_seat 는 그림 없음(앉는 칸 표식)


# ---------------------------------------------------------------- 바닥·벽·창
def floor_img(P):
    im = Img(W, H - WALL_H)
    fl, ln = P["floor"], rgb(P["floor_line"])
    wood = P.get("wood", P["floor"][0][0] > 200)
    for y in range(H - WALL_H):
        for x in range(W):
            if wood:  # 가로 널(5px) + 엇갈린 이음매
                pr = y // 5
                c = rgb(fl[(pr + (x + pr * 23) // 48) % 2])
                if y % 5 == 4 or (x + pr * 17) % 48 == 0:
                    c = ln
                elif hsh(x, y, 3) % 23 == 0:
                    c = mul(c, 0.95)
            else:  # 카펫: 점박이 + 옅은 타일 줄눈(32px)
                c = rgb(fl[0 if hsh(x, y, 5) % 9 else 1])
                if hsh(x, y, 6) % 31 == 0:
                    c = mul(c, 1.08)
                if x % 32 == 0 or y % 32 == 0:
                    c = ln
            im.put(x, y, c)
    return im


def view_img(P, night):
    """창밖: 하늘 그라데이션 + PixelLab 풍경(좌우 반전 이어붙여 480폭). 480x80."""
    v = Image.open(RAW / f"raw_view_{P['view']}_try1.png").convert("RGBA")
    full = Image.new("RGBA", (W, 80))
    full.paste(v, (0, 0)); full.paste(v.transpose(Image.FLIP_LEFT_RIGHT), (240, 0))
    top, hor = P["sky"]
    if night:
        top, hor = (12, 18, 46), (44, 54, 100)
    sky = Image.new("RGBA", (W, 80))
    for y in range(80):
        c = mix(top, hor, y / 79)
        for x in range(W):
            sky.putpixel((x, y), c)
    if night:
        for x in range(W):
            for y in range(40):
                if hsh(x, y, 9) % 300 == 0:
                    sky.putpixel((x, y), (230, 234, 255, 255))
    sky.alpha_composite(full)
    px = sky.load()
    out = Img(W, 80)
    for y in range(80):
        for x in range(W):
            c = px[x, y]
            if night:
                a = full.getpixel((x, y))
                if a[3] > 0:  # 건물: 어둡게 + 창 불빛
                    r, g, b = c[0] * 0.28, c[1] * 0.32, c[2] * 0.5
                    if x % 4 == 1 and y % 4 == 1 and hsh(x // 4, y // 4, 11) % 3 == 0 and sum(a[:3]) > 200:
                        r, g, b = 255, 214, 120
                    c = (int(r), int(g), int(b), 255)
            out.put(x, y, tuple(c[:3]) + (255,))
    return out


def draw_wall(im, P, wins, view):
    wall, wdk, trim = rgb(P["wall"]), rgb(P["wall_dk"]), rgb(P["trim"])
    im.rect(0, 0, W, WALL_H, wall)
    im.rect(0, 0, W, 6, wdk)
    im.rect(0, 6, W, 1, trim)
    for (x, y, w, h) in wins:
        fr = rgb(P["frame"])
        im.rect(x - 2, y - 2, w + 4, h + 4, OUTLINE)
        im.rect(x - 1, y - 1, w + 2, h + 2, fr)
        for yy in range(h):
            for xx in range(w):
                im.put(x + xx, y + yy, view.p[min(79, y + yy)][x + xx])
        for yy in range(h):  # 유리 반사(대각 줄)
            for xx in range(w):
                d = (xx - yy * 1) % 56
                if d < 3 or 12 < d < 14:
                    im.put(x + xx, y + yy, mix(im.p[y + yy][x + xx], (255, 255, 255, 255), 0.16))
        step = 58 if len(wins) == 1 and w > 300 else 46
        for mx in range(x + step, x + w - 4, step):  # 멀리언
            im.rect(mx, y, 2, h, fr); im.rect(mx - 1, y, 1, h, OUTLINE)
        for t in range(P["blinds"]):  # 블라인드(내려온 부분)
            im.rect(x, y + t, w, 1, (232, 228, 210, 255) if t % 3 else (196, 190, 170, 255))
    # 창턱 + 걸레받이
    im.rect(0, 72, W, 8, wdk); im.rect(0, 72, W, 1, trim); im.rect(0, 79, W, 1, mul(wdk, 0.7))
    for x in range(0, W, 24):
        im.rect(x + 6, 74, 12, 3, mul(wdk, 0.86))


def sign_overlay(im, P):
    x, y = 158, 4
    im.box(x, y, 164, 46, rgb(P["sign"]), (16, 18, 24, 255))
    im.rect(x + 3, y + 3, 158, 40, mul(rgb(P["sign"]), 1.25))
    text(im, "ANON OFFICE", x + 36, y + 16, (255, 255, 255, 255), 2)
    im.blit(billboard(), 362, 2)


WINS = {
    "a": [(8, 12, 464, 58)],
    "b": [(8, 14, 136, 56), (336, 14, 136, 56)],
    "c": [(8, 32, 464, 38)],
}


# ---------------------------------------------------------------- 합성
def compose(key, night, seated=False):
    P = PAL[key]
    objs = build_objs(key)
    im = Img(W, H)
    fl = floor_img(P)
    for y in range(H - WALL_H):
        for x in range(W):
            im.put(x, y + WALL_H, fl.p[y][x])
    draw_wall(im, P, WINS[key], view_img(P, night))
    wdk, trim = rgb(P["wall_dk"]), rgb(P["trim"])
    for r in range(5, ROWS):  # 좌우 벽 기둥(0·29열)
        for c in (0, COLS - 1):
            im.rect(c * 16, r * 16, 16, 16, wdk)
            im.rect(c * 16 + (15 if c == 0 else 0), r * 16, 1, 16, trim if c == 0 else mul(wdk, 0.75))
    items = []
    seats = []
    for ob in objs:
        sp = sprite_for(ob, P, key)
        c, r, w, h = ob["col"], ob["row"], ob["w"], ob["h"]
        if ob.get("seat"):
            seats.append((c, r, ob.get("group", "")))
        if sp is None:
            continue
        bottom = (r + h) * 16
        x = c * 16
        if ob["kind"] == "partition":
            y = (r + 2) * 16 - sp.h
        elif ob["kind"] == "glass":
            y = bottom - sp.h
        else:
            y = bottom - sp.h
        layer = 0 if ob["kind"] in ("mat", "pizza") else (1 if ob["kind"] in ("chair", "sofa") else 2)
        items.append((bottom, layer, x, y, sp, ob))
        ob["_rect"] = (x, y, sp.w, sp.h)
    chars = []
    if seated:
        for i, (c, r, g) in enumerate(sorted(seats, key=lambda s: (s[1], s[0]))):
            f = ("f_%d" if i % 2 else "m_%d") % (i // 2 % 8)
            sit = Img.load(CHARS / f"{f}_sit.png")
            items.append(((r + 1) * 16, 1.5, c * 16, r * 16 - 16, sit, None))
    for bottom, layer, x, y, sp, ob in sorted(items, key=lambda t: (t[0], t[1], t[2])):
        im.blit(sp, x, y)
    sign_overlay(im, P)
    pil = to_pil(im)
    if night:
        pil = night_light(pil, key, objs, seats)
    return pil, objs, seats


def to_pil(im):
    p = Image.new("RGB", (im.w, im.h))
    p.putdata([c[:3] for row in im.p for c in row])
    return p


def night_light(pil, key, objs, seats):
    tint = {"a": (0.86, 0.9, 1.0), "b": (0.8, 0.82, 0.95), "c": (0.4, 0.46, 0.7)}[key]
    dark = ImageChops.multiply(pil, Image.new("RGB", pil.size, tuple(int(255 * t) for t in tint)))
    glow = Image.new("RGB", pil.size, (0, 0, 0))
    d = ImageDraw.Draw(glow)
    for (c, r, g) in seats:  # 모니터 불빛이 의자 쪽으로 번진다
        cx, cy = c * 16 + 8, r * 16 + 6
        col = (60, 96, 150) if key != "c" else (70, 120, 200)
        d.ellipse((cx - 22, cy - 18, cx + 22, cy + 22), fill=col)
    if key == "c":
        for ob in objs:
            if ob["kind"] == "cell" and ob["opts"].get("acc") == "lamp":
                cx, cy = ob["col"] * 16 + 12, ob["row"] * 16 + 8
                d.ellipse((cx - 26, cy - 22, cx + 26, cy + 26), fill=(150, 108, 44))
            if ob["kind"] in ("vending", "fridge"):
                cx, cy = ob["col"] * 16 + 8, ob["row"] * 16 + 8
                d.ellipse((cx - 20, cy - 18, cx + 20, cy + 22), fill=(60, 90, 120))
        for cx in (26, 22):  # 탕비·소파 쪽 천장등 한두 개만 켜짐
            pass
        d.ellipse((30, 250, 170, 320), fill=(86, 76, 52))
        d.ellipse((290, 90, 380, 170), fill=(70, 62, 44))
    else:
        d.rectangle((0, 150, W, H), fill=(18, 16, 8))  # 천장등 아래 따뜻한 바닥 반사
    glow = glow.filter(ImageFilter.GaussianBlur(7))
    lit = ImageChops.add(dark, glow)
    mask = Image.new("L", pil.size, 255)
    md = ImageDraw.Draw(mask)
    for (x, y, w, h) in WINS[key]:
        md.rectangle((x - 2, y - 2, x + w + 1, y + h + 1), fill=0)
    return Image.composite(lit, pil, mask)


# ---------------------------------------------------------------- 검사
def check(key, objs, seats):
    blocked = set()
    for r in range(ROWS):
        for c in range(COLS):
            if r < 5 or c in (0, COLS - 1):
                blocked.add((c, r))
    for ob in objs:
        if ob.get("solid", True) and ob["kind"] not in ("chair", "sofa_seat", "mat", "pizza", "sofa"):
            for dc in range(ob["w"]):
                for dr in range(ob["h"]):
                    blocked.add((ob["col"] + dc, ob["row"] + dr))
        if ob["kind"] == "sofa":  # 소파 몸체는 앉는 칸(sofa_seat)이 걷는 칸이다
            pass
    seat_set = {(c, r) for (c, r, g) in seats}
    for s in seat_set:
        assert s not in blocked, (key, "앉는 칸이 막힘", s)
    seen, q = {SPAWN}, deque([SPAWN])
    while q:
        c, r = q.popleft()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c + dc, r + dr)
            if 0 <= n[0] < COLS and 0 <= n[1] < ROWS and n not in blocked and n not in seen:
                seen.add(n); q.append(n)
    miss = sorted(s for s in seat_set if s not in seen)
    assert not miss, (key, "도달 불가 앉는 칸", miss)
    for sp in ((13, 18), (14, 18), (15, 18), (16, 18)):
        assert sp in seen, (key, "스폰 후보 칸 막힘", sp)
    assert len(seat_set) >= 15, (key, len(seat_set))
    for ob in objs:  # 슬롯 침범 검사(가구 그림 영역)
        if "_rect" not in ob:
            continue
        x, y, w, h = ob["_rect"]
        for nm, (sx, sy, sw, sh) in SLOTS.items():
            assert x + w <= sx or x >= sx + sw or y + h <= sy or y >= sy + sh, (key, ob["kind"], "슬롯 침범", nm)
    return blocked


def label(canvas, xy, s, size=18):
    ImageDraw.Draw(canvas).text(xy, s, font=ImageFont.truetype(FONT_PATH, size, index=6), fill=(20, 20, 24))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    day, nite, layouts = {}, {}, {}
    for key in "abc":
        pil_d, objs, seats = compose(key, False)
        pil_n, _, _ = compose(key, True)
        pil_s, _, _ = compose(key, False, seated=True)
        blocked = check(key, objs, seats)
        for tag, p in (("day", pil_d), ("night", pil_n)):
            p.save(OUT / f"office_{key}_{tag}_1x.png")
            p.resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"office_{key}_{tag}_2x.png")
        pil_s.resize((W * 2, H * 2), Image.NEAREST).save(OUT / f"office_{key}_day_seated_2x.png")
        mk = pil_d.resize((W * 2, H * 2), Image.NEAREST)
        dr = ImageDraw.Draw(mk)
        for (x, y, w, h) in WINS[key]:
            dr.rectangle((x * 2, y * 2, (x + w) * 2, (y + h) * 2), outline=(255, 0, 255), width=3)
        for nm, (x, y, w, h) in SLOTS.items():
            dr.rectangle((x * 2, y * 2, (x + w) * 2, (y + h) * 2), outline=(255, 160, 0), width=2)
        for i, (c, r, g) in enumerate(sorted(seats, key=lambda s: (s[1], s[0]))):
            dr.rectangle((c * 32 + 2, r * 32 + 2, c * 32 + 29, r * 32 + 29), outline=(0, 220, 60), width=3)
        dr.rectangle((SPAWN[0] * 32, SPAWN[1] * 32, SPAWN[0] * 32 + 31, SPAWN[1] * 32 + 31), outline=(255, 255, 0), width=3)
        mk.save(OUT / f"office_{key}_seats_2x.png")
        day[key], nite[key] = pil_d, pil_n
        groups = {}
        for (c, r, g) in seats:
            groups.setdefault(g, []).append([c, r])
        layouts[key] = {
            "title": PAL[key]["title"],
            "window_rects_px": [list(w) for w in WINS[key]],
            "window_note": "창 영역에만 비·눈·밤 효과. 이름판·전광판 슬롯이 일부 겹침(슬롯이 위에 그려짐)",
            "slots": {k: list(v) for k, v in SLOTS.items()},
            "spawn": list(SPAWN), "spawn_candidates": [[c, 18] for c in (13, 14, 15, 16)],
            "seat_count": len(seats), "seats_by_group": {g: sorted(v) for g, v in groups.items()},
            "blocked_tiles": sorted([c, r] for (c, r) in blocked if 5 <= r and c not in (0, COLS - 1)),
            "objects": [{k: v for k, v in o.items() if not k.startswith("_")} for o in objs],
        }
    (OUT / "layout.json").write_text("")  # 자리 확보 후 아래에서 안별로 쓴다
    (OUT / "layout.json").unlink()
    for key, v in layouts.items():
        (OUT / f"layout_{key}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1))
    sheet = Image.new("RGB", (W * 3 + 16 * 4, H * 2 + 150), (232, 232, 236))
    for i, key in enumerate("abc"):
        x = 16 + i * (W + 16)
        label(sheet, (x, 8), PAL[key]["title"] + f" · 앉는 칸 {layouts[key]['seat_count']}")
        sheet.paste(day[key], (x, 40))
        label(sheet, (x, 40 + H + 6), "밤(같은 안)", 14)
        sheet.paste(nite[key], (x, 40 + H + 30))
    sheet.crop((0, 0, sheet.width, 40 + H + 30 + H + 12)).save(OUT / "compare_all.png")
    print("ok", OUT, {k: v["seat_count"] for k, v in layouts.items()})


if __name__ == "__main__":
    main()

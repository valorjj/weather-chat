#!/usr/bin/env python3
"""T74: office_floor(초대 전용 사내 익명방, 사무실 내부) 본 제작 (ADR-151·153·154).

T72 후보 A안(밝은 IT 오픈오피스, 바닥은 회갈색) 기준. 가구·바닥·벽은 코드로 그리고, 통창 밖 도심 풍경만 T72에서 받은
PixelLab 원본(view_a, 크레딧 이미 사용)을 다시 쓴다 — 이번 실행은 PixelLab 호출 0회.

ADR-154: 책상에서는 모니터를 보고 앉는다(뒷모습). 그래서 책상 그림은 [모니터 / 책상 / 의자 등받이] 3칸 높이 한 장이고,
맨 아랫줄(의자 줄)이 '앉는 decor 밑동'이다. 앉는 칸 = 그 바로 아래 칸(벤치 규칙 그대로). 앉은 사람은 의자 위에 그려지고
머리 위에 모니터 화면이 보인다. 회의 테이블도 같은 구조(남쪽 변에 4석), 소파만 벤치처럼 정면 앉기.

실행: python3 tools/build_office_floor.py
출력: client/public/assets/{tiles/office_tiles.png, decor/office_*.png, maps/office_floor_v0.json}
      (뒷모습 앉은 그림 `*_sit_n.png` 은 tools/build_office_sit_back.py)
"""
import json
import math
import sys
from collections import deque
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_office_floor_candidates import (  # noqa: E402
    PAL, SLOTS, SPAWN, WINS, draw_wall, floor_img, s_cabinet, s_counter, s_fridge, s_mat, s_plant_big, s_plant_small, s_printer,
    s_small_table, s_sofa, s_trash, s_water, view_img, rgb, mul, mix,
)
from build_riverside_park_candidates import OUTLINE, T, Img, hsh  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
RAW = ROOT / "tools" / "third_party" / "pixellab_office_floor" / "candidates"
W, H = 30, 20
PW, PH = 480, 320
WALL_H = 80
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(다른 템플릿과 같은 값)
P = PAL["a"]
SPAWN_TILES = [(x, 18) for x in range(11, 19)]
BOARD_TILE = (16, 17)  # 현황판은 화면 밖 HTML 이라 맵 위치는 논리용(서버 규칙: 정확히 1개, 옆 칸에 닿아야 함)
SEAT_NAMES = ("office_seat", "office_meet", "office_sofa")
NORTH_SEAT_NAMES = ("office_seat", "office_meet")  # 모니터·테이블을 보고 앉는(뒷모습) 앉는 decor. client/src/game/sit.ts 와 같아야 한다
DESK_COLS = (2, 5, 8, 11, 14)  # 책상 한 줄 5개(칸 c 에 의자, c+1 은 옆 책상)
SEAT_ROWS = (8, 12, 16)  # 앉는 칸 줄. 그림은 그 위 3칸(s-3..s-1)


# ---------------------------------------------------------------- 가구
def pad16(im):
    """높이를 16의 배수로(위쪽을 투명으로 채움). decor 그림은 칸에 맞춘다."""
    h = (im.h + 15) // 16 * 16
    if h == im.h:
        return im
    out = Img(im.w, h)
    out.blit(im, 0, h - im.h)
    return out


def chair_back(im, x, y):
    """뒷모습 의자: 등받이(앉은 사람의 아래쪽 등을 가린다)와 기둥·바퀴. 16칸 폭 기준 (x, y) = 칸 왼쪽 위"""
    ch, cd, cl = rgb(P["chair"]), rgb(P["chair_dk"]), rgb(P["chair_lt"])
    im.rect(x + 2, y + 9, 12, 5, OUTLINE)
    im.rect(x + 3, y + 10, 10, 3, ch)
    im.rect(x + 3, y + 10, 10, 1, cl)
    im.rect(x + 3, y + 12, 10, 1, cd)
    im.rect(x + 7, y + 14, 2, 1, OUTLINE)
    im.rect(x + 4, y + 15, 8, 1, OUTLINE)


def desk_surface(im, left_open, right_open):
    """책상 윗면(y18~23)과 앞판(y24~31). 두 칸 책상이라 안쪽 가장자리는 선 없이 이어진다."""
    top, front = rgb(P["desk_top"]), rgb(P["desk_front"])
    x0, x1 = (0 if left_open else 1), (16 if right_open else 15)
    im.rect(x0, 17, x1 - x0, 1, mul(top, 0.7))
    im.rect(x0, 18, x1 - x0, 6, top)
    im.rect(x0, 18, x1 - x0, 1, mul(top, 1.0))
    im.rect(x0, 24, x1 - x0, 8, front)
    im.rect(x0, 24, x1 - x0, 1, mul(front, 0.72))
    im.rect(x0, 31, x1 - x0, 1, mul(front, 0.7))
    if not left_open:
        im.rect(0, 17, 1, 15, OUTLINE)
    if not right_open:
        im.rect(15, 17, 1, 15, OUTLINE)


def s_office_seat():
    """16x48: 모니터(화면이 이쪽을 본다) · 책상 · 의자 등받이. 앉는 칸은 이 그림 아래 칸."""
    im = Img(16, 48)
    mc = rgb(P["mon"])
    desk_surface(im, left_open=False, right_open=True)
    im.rect(0, 32, 2, 8, OUTLINE)  # 책상 다리(왼쪽 끝)
    im.rect(0, 32, 1, 8, mul(rgb(P["desk_front"]), 0.6))
    im.box(2, 1, 12, 14, mc, (28, 32, 42, 255))
    im.rect(3, 2, 10, 10, (150, 196, 238, 255))  # 화면
    im.rect(3, 2, 10, 2, (214, 232, 250, 255))
    for (x, y, w, c) in ((4, 5, 5, (255, 255, 255, 255)), (4, 7, 7, (246, 250, 255, 255)), (4, 9, 4, (255, 184, 120, 255))):
        im.rect(x, y, w, 1, c)
    im.rect(10, 7, 2, 3, (92, 160, 220, 255))
    im.put(11, 13, (120, 230, 150, 255))
    im.rect(7, 15, 2, 3, mul(mc, 0.8))
    im.rect(5, 17, 6, 1, mul(mc, 0.7))
    im.rect(4, 20, 8, 2, (206, 212, 224, 255))  # 키보드
    for x in range(5, 11, 2):
        im.put(x, 20, (240, 244, 250, 255))
    im.rect(12, 21, 2, 2, (230, 234, 242, 255))  # 마우스
    chair_back(im, 0, 32)
    return im


def s_office_desk_ext(acc):
    """16x48: 두 칸 책상의 옆 칸(의자·모니터 없음). 서랍 + 소품."""
    im = Img(16, 48)
    desk_surface(im, left_open=True, right_open=False)
    front = rgb(P["desk_front"])
    im.rect(14, 32, 2, 8, OUTLINE)
    im.rect(15, 32, 1, 8, mul(front, 0.6))
    im.rect(3, 24, 9, 1, OUTLINE)  # 서랍
    im.rect(3, 28, 9, 1, mul(front, 0.7))
    im.rect(7, 26, 2, 1, (120, 128, 144, 255))
    im.rect(7, 30, 2, 1, (120, 128, 144, 255))
    if acc == "mug":
        im.box(9, 19, 3, 3, (250, 250, 250, 255)); im.put(12, 20, OUTLINE)
        im.rect(2, 20, 4, 2, (250, 244, 214, 255))
    elif acc == "papers":
        im.rect(3, 19, 7, 4, OUTLINE); im.rect(4, 20, 5, 2, (250, 250, 244, 255)); im.rect(5, 19, 3, 1, (240, 230, 190, 255))
    elif acc == "plant":
        im.box(9, 17, 4, 3, (200, 120, 80, 255)); im.rect(9, 13, 4, 4, (60, 170, 90, 255)); im.rect(10, 12, 2, 1, (90, 200, 110, 255))
    elif acc == "cups":
        for x, y in ((3, 19), (6, 20), (10, 18)):
            im.box(x, y, 3, 3, (240, 236, 226, 255)); im.put(x + 1, y, (120, 80, 50, 255))
    return im


def s_office_meet():
    """64x48: 회의 테이블(윗면에 노트북·컵) + 남쪽 변에 의자 4개의 등받이. 앉는 칸은 이 그림 아래 4칸."""
    im = Img(64, 48)
    top, front = rgb(P["desk_top"]), rgb(P["desk_front"])
    im.rect(0, 6, 64, 28, OUTLINE)
    im.rect(1, 7, 62, 20, top)
    im.rect(1, 7, 62, 1, mul(top, 0.9))
    im.rect(1, 27, 62, 6, front)
    im.rect(1, 27, 62, 1, mul(front, 0.72))
    for x in (3, 58):
        im.rect(x, 34, 3, 6, OUTLINE)
    for i in range(4):
        x = i * 16
        if i % 2 == 0:  # 노트북(뒷면이 아니라 화면이 이쪽을 본다)
            im.box(x + 3, 9, 10, 7, (46, 52, 66, 255), (28, 32, 42, 255)); im.rect(x + 4, 10, 8, 4, (150, 196, 238, 255)); im.rect(x + 4, 17, 8, 2, (176, 184, 198, 255))
        else:
            im.box(x + 6, 11, 3, 3, (250, 250, 250, 255)); im.put(x + 9, 12, OUTLINE)
            im.rect(x + 10, 14, 4, 3, (250, 244, 214, 255)); im.rect(x + 2, 12, 3, 2, (255, 214, 120, 255))
        chair_back(im, x, 32)
    return im


def s_office_sofa():
    im = Img(48, 32)
    im.blit(s_sofa(3, P), 0, 2)
    return im


def s_counter_wide(item):
    return pad16(s_counter(P, item))


# ---------------------------------------------------------------- 배치 (이름, 이미지, 칸 col,row 은 밑동 줄 기준 발자국 왼쪽 위, 발자국 폭·높이)
def build_items():
    sprites = {
        "office_seat": s_office_seat(),
        "office_meet": s_office_meet(),
        "office_sofa": s_office_sofa(),
        "office_desk_ext_mug": s_office_desk_ext("mug"),
        "office_desk_ext_papers": s_office_desk_ext("papers"),
        "office_desk_ext_plant": s_office_desk_ext("plant"),
        "office_desk_ext_cups": s_office_desk_ext("cups"),
        "office_plant_big_a": pad16(s_plant_big(1)),
        "office_plant_big_b": pad16(s_plant_big(3)),
        "office_plant_small": pad16(s_plant_small()),
        "office_printer": pad16(s_printer()),
        "office_water": pad16(s_water()),
        "office_fridge": pad16(s_fridge()),
        "office_cabinet": pad16(s_cabinet()),
        "office_trash": pad16(s_trash()),
        "office_coffee_table": pad16(s_small_table()),
        "office_counter": s_counter_wide(""),
        "office_counter_sink": s_counter_wide("sink"),
        "office_counter_coffee": s_counter_wide("coffee"),
        "office_counter_kettle": s_counter_wide("kettle"),
        "office_counter_micro": s_counter_wide("micro"),
    }
    items = []  # (name, col, row, w, h)  — 발자국. 그림은 발자국 아랫변에 맞춘다

    def add(name, c, r, w=1, h=1):
        items.append((name, c, r, w, h))

    accs = ("mug", "papers", "plant", "cups")
    for s in SEAT_ROWS:
        for i, c in enumerate(DESK_COLS):
            add("office_seat", c, s - 3, 1, 3)
            add(f"office_desk_ext_{accs[(i + s) % 4]}", c + 1, s - 3, 1, 3)
    add("office_meet", 21, 5, 4, 3)
    add("office_sofa", 20, 11, 3, 2)
    add("office_coffee_table", 21, 15)
    add("office_plant_big_a", 28, 6); add("office_plant_big_b", 17, 14); add("office_plant_big_a", 19, 8); add("office_plant_big_b", 1, 15)
    add("office_fridge", 2, 18)
    for i, n in enumerate(("office_counter_sink", "office_counter_coffee", "office_counter_kettle", "office_counter_micro", "office_counter")):
        add(n, 3 + i, 18)
    add("office_water", 9, 18)
    add("office_printer", 25, 18, 2, 1); add("office_cabinet", 28, 17); add("office_plant_small", 24, 19); add("office_trash", 20, 18)
    return sprites, items


def footprint_blocked(items):
    blocked = set()
    for _n, c, r, w, h in items:
        for dc in range(w):
            for dr in range(h):
                blocked.add((c + dc, r + dr))
    return blocked


def seat_tiles(items):
    """서버 SEAT_DECOR 규칙과 같다: 앉는 decor 밑동 줄 바로 아래 칸. {칸: 'up'|'down'}"""
    out = {}
    for n, c, r, w, h in items:
        if n in SEAT_NAMES:
            for i in range(w):
                out[(c + i, r + h)] = "up" if n in NORTH_SEAT_NAMES else "down"
    return out


def check_layout(items):
    blocked = footprint_blocked(items)
    taken = {}
    for n, c, r, w, h in items:
        for dc in range(w):
            for dr in range(h):
                t = (c + dc, r + dr)
                assert t not in taken, f"{n}{t} 가 {taken[t]} 와 발자국 겹침"
                taken[t] = n
                assert 1 <= t[0] < W - 1 and 5 <= t[1] <= H - 1, f"{n}{t} 가 걷는 영역 밖"
    walls = {(x, y) for y in range(H) for x in range(W) if x in (0, W - 1) or y < 5}
    blocked |= walls
    for s in SPAWN_TILES + [BOARD_TILE]:
        assert s not in blocked, f"스폰·게시판 {s} 가 막힘"
    seats = seat_tiles(items)
    assert len(seats) >= 15, len(seats)
    seen, q = {SPAWN_TILES[0]}, deque([SPAWN_TILES[0]])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= n[0] < W and 0 <= n[1] < H and n not in blocked and n not in seen:
                seen.add(n); q.append(n)
    for s in SPAWN_TILES:
        assert s in seen, f"스폰 {s} 도달 불가"
    for s in seats:
        assert s in seen, f"앉는 칸 {s} 도달 불가"
    sx, sy, sw, sh = SLOTS["place_sign"]
    bx, by, bw, bh = SLOTS["billboard"]
    for n, c, r, w, h in items:  # 슬롯은 벽(행 0~4)이라 가구와 안 겹쳐야 한다
        top = (r + h) * 16 - 48 if n in SEAT_NAMES else r * 16
        assert top >= WALL_H - 8 and r * 16 >= 80, f"{n} 가 벽 슬롯 영역 침범"
    return blocked, seats


# ---------------------------------------------------------------- 바닥·벽·밤 덧그림
def ground_image():
    fl = floor_img(P)  # 480x240
    im = Img(PW, PH - WALL_H)
    for y in range(PH - WALL_H):
        for x in range(PW):
            im.put(x, y, fl.p[y][x])
    wdk, trim = rgb(P["wall_dk"]), rgb(P["trim"])
    for r in range(5, H):  # 좌우 벽 기둥(0·29열)
        for c in (0, W - 1):
            im.rect(c * 16, r * 16 - WALL_H, 16, 16, wdk)
            im.rect(c * 16 + (15 if c == 0 else 0), r * 16 - WALL_H, 1, 16, trim if c == 0 else mul(wdk, 0.75))
    im.blit(s_mat(), 14 * 16, 19 * 16 - WALL_H)  # 입구 매트(걸어 지나는 칸)
    return im


def wall_image():
    full = Img(PW, PH)
    draw_wall(full, P, WINS["a"], view_img(P, False))
    return full.crop(0, 0, PW, WALL_H)


def raw_view_alpha():
    v = Image.open(RAW / "raw_view_a_try1.png").convert("RGBA")
    full = Image.new("RGBA", (PW, 80))
    full.paste(v, (0, 0)); full.paste(v.transpose(Image.FLIP_LEFT_RIGHT), (240, 0))
    return full


GLOW_GAIN = 1.8  # TodFx 가 덧그림을 0.6 x 밤 정도로 깔기 때문에 미리 키워 둔다


def glow_image(items):
    """밤에 더하기 합성으로 얹는 480x320: ① 창밖 도시 불빛·별 ② 모니터·노트북 화면 번짐. 이름판·전광판 슬롯 위는 지운다."""
    out = Img(PW, PH)
    view = raw_view_alpha()
    wx, wy, ww, wh = WINS["a"][0]
    step = 58
    mullions = [wx + step * k for k in range(1, (ww - 4) // step + 1)]
    for y in range(wy, wy + wh):
        for x in range(wx, wx + ww):
            if any(abs(x - m) <= 1 for m in mullions):
                continue
            a = view.getpixel((x, y))
            if a[3] > 0:
                if x % 3 == 1 and y % 3 == 1 and hsh(x // 3, y // 3, 11) % 3 != 0 and sum(a[:3]) > 200:
                    out.put(x, y, (255, 222, 130, 255))
                    out.put(x + 1, y, (255, 200, 100, 255))
            elif y < wy + 30 and hsh(x, y, 9) % 120 == 0:
                out.put(x, y, (230, 234, 255, 255))
    glows = []
    for n, c, r, w, h in items:
        if n == "office_seat":
            glows.append((c * 16 + 8, (r + h) * 16 - 48 + 7, 30, (80, 140, 230)))
        elif n == "office_meet":
            glows += [(c * 16 + i * 16 + 8, (r + h) * 16 - 48 + 12, 28, (80, 140, 230)) for i in (0, 2)]
        elif n == "office_counter_coffee":
            glows.append((c * 16 + 8, (r + 1) * 16 - 16, 10, (200, 90, 70)))
        elif n == "office_printer":
            glows.append((c * 16 + 22, (r + 1) * 16 - 16, 9, (70, 130, 190)))
    for cx, cy, rad, col in glows:
        for y in range(cy - rad, cy + rad + 1):
            for x in range(cx - rad, cx + rad + 1):
                d = math.hypot(x - cx, y - cy)
                if d <= rad and 0 <= x < PW and 5 * 16 <= y < PH:
                    k = 1.0 * (1 - d / rad) ** 1.5
                    o = out.p[y][x]
                    out.put(x, y, tuple(min(255, int(o[i] + col[i] * k * 1.0)) for i in range(3)) + (max(o[3], int(255 * min(1, k * 1.4))),))
    # 알파가 불투명한 점은 그대로, 번짐(약한 알파)은 알파로 약하게: PNG 알파 = 세기
    sx, sy, sw, sh = SLOTS["place_sign"]
    bx, by, bw, bh = SLOTS["billboard"]
    for (x0, y0, w, h) in ((sx, sy, sw, sh), (bx, by, bw, bh)):
        out.rect(x0, y0, w, h, T)
    for y in range(PH):
        for x in range(PW):
            r, g, b, a = out.p[y][x]
            if a:
                f = min(1.0, GLOW_GAIN)
                out.p[y][x] = (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)), a)
    return out


# ---------------------------------------------------------------- 맵 JSON
def build_map(items, blocked, sprites):
    collision = [COLLISION_GID if (x, y) in blocked or x in (0, W - 1) or y < 5 else 0 for y in range(H) for x in range(W)]
    objects, nid = [], 1

    def add(name, typ, x, y, w=16, h=16):
        nonlocal nid
        objects.append({"id": nid, "name": name, "type": typ, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True})
        nid += 1

    for i, (tx, ty) in enumerate(SPAWN_TILES):
        add(f"spawn_{i + 1}", "spawn", tx * 16, ty * 16)
    add("board", "board", BOARD_TILE[0] * 16, BOARD_TILE[1] * 16)
    add("office_wall", "decor_image", 0, 0, PW, WALL_H)
    add("office_ground", "decor_image", 0, WALL_H, PW, PH - WALL_H)
    for n, c, r, w, h in items:
        im = sprites[n]
        add(n, "decor_image", c * 16, (r + h) * 16 - im.h, im.w, im.h)
    for i, (x, y, w, h) in enumerate(WINS["a"]):
        add(f"window_{i}", "window", x, y, w, h)  # 통창(비·눈·밤 톤은 이 사각형 안에만, 이름판·전광판 슬롯은 뺀다)
    add("billboard", "billboard", *SLOTS["billboard"])
    add("place_sign", "place_sign", *SLOTS["place_sign"])
    return {
        "compressionlevel": -1, "height": H, "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [1] * (W * H)},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [0] * (W * H)},
        ],
        "nextlayerid": 5, "nextobjectid": nid, "orientation": "orthogonal", "renderorder": "right-down", "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [{"columns": 3, "firstgid": 1, "image": "../tiles/office_tiles.png", "imageheight": 16, "imagewidth": 48, "margin": 0,
                      "name": "office_tiles", "spacing": 0, "tilecount": 3, "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": W,
    }


def main():
    for sub in ("decor", "maps", "tiles"):
        (ASSETS / sub).mkdir(parents=True, exist_ok=True)
    sprites, items = build_items()
    blocked, seats = check_layout(items)
    tiles = Img(48, 16)  # collision gid 3 까지 타일셋 안에 있어야 Phaser 가 읽는다(다른 템플릿과 같다). 바닥 그림은 decor 이 덮는다
    for i in range(3):
        tiles.rect(i * 16, 0, 16, 16, rgb(P["floor"][i % 2]))
    tiles.save(ASSETS / "tiles" / "office_tiles.png")
    for name, im in sprites.items():
        im.save(ASSETS / "decor" / f"{name}.png")
    wall, ground, glow = wall_image(), ground_image(), glow_image(items)
    wall.save(ASSETS / "decor" / "office_wall.png")
    ground.save(ASSETS / "decor" / "office_ground.png")
    glow.save(ASSETS / "decor" / "office_glow.png")
    (ASSETS / "maps" / "office_floor_v0.json").write_text(
        json.dumps(build_map(items, blocked, sprites), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    n_seat = len(seats)
    print(f"office_floor assets written to {ASSETS}: 앉는 칸 {n_seat} (뒷모습 {sum(1 for d in seats.values() if d == 'up')}, 정면 {sum(1 for d in seats.values() if d == 'down')})")


if __name__ == "__main__":
    main()

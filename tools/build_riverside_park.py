#!/usr/bin/env python3
"""R14: riverside_park(하천·공원 산책로) 템플릿 정식 조립 (ADR-112, docs/10-regions.md §11~12). 표준 라이브러리만, 결정적(재실행 바이트 동일).

R13 후보(tools/third_party/riverside_park_candidates/ 의 PixelLab 원본 + build_riverside_park_candidates.py 의 코드 그림)를 가져와
다듬은 뒤 게임 에셋 규칙(docs/06-assets-2d.md)대로 client/public/assets/ 에 쓴다. PixelLab 호출 없음(운동기구·정자 큰 재생성본 raw_*_l_try1 은 이미 받아 둠).

다듬기(ADR-112):
  - 자전거길: 점선 2px(칸마다 16px 길이), 바닥 자전거 그림·화살표는 2px 선으로 다시 그려 키움(24x12·18x8).
  - 운동기구 2·정자 1: 나무(48x56)에 맞게 PixelLab 큰 재생성본(64x48·80x64)으로 교체. 모든 소품은 16 배수 캔버스에 아래·가운데 맞춤.
  - 흙길: 큰 얼룩·자갈 알갱이·마른 풀·밟힌 자국 질감 추가(dirt_px).
  - 원경 밤 창문 불빛: 빌딩 외곽선 쌍을 찾아 창문 격자 칸 표를 client/src/game/parkFarWindows.ts 로 쓴다(buildingLights 가 읽음).
  - 실제 다리·건물 이름과 로고 없음(다리·스카이라인은 일반 모양).

출력:
  tiles/park_tiles.png                       바닥 타일(가로 16*N): 잔디 3·흙 3·자전거길 4·잔디↔흙 가장자리 타일(이름순). gid = index + 1
  decor/park_far_v{0..2}.png                 480x64 원경(하늘·능선·스카이라인·다리·물·갈대)
  decor/park_{bank,mark_bike,mark_bike_l,mark_arrow,mark_arrow_l,blanket}.png   바닥에 깔리는 그림(depth 2, 충돌 없음)
  decor/park_{tree_a,tree_b,pine,flowerbed_pink,flowerbed_violet,flowerbed_red,hedge,pampas,gym_walker,gym_bars,pavilion}.png
  maps/riverside_park_v{0..2}.json           30x20 Tiled 맵 (station_cross 와 같은 연출 슬롯: 전광판·이름판·스폰·거치대; 차도·버스 차선·횡단보도·택시 베이 없음)
  ../../src/game/parkFarWindows.ts           원경 창문 칸 표(자동 생성)
실행: python3 tools/build_riverside_park.py [--preview]   (--preview: 확인용 목업 3배 확대본을 tools/third_party/riverside_park_candidates/_final_v{n}.png 에도 쓴다)
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_riverside_park_candidates as C  # noqa: E402
from build_riverside_park_candidates import OUTLINE, T, Img, hsh  # noqa: E402
from map_variants import RIVERSIDE_PARK_VARIANTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
WINDOWS_TS = ROOT / "client" / "src" / "game" / "parkFarWindows.ts"
CAND = C.OUT
W, H = 30, 20
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(station_cross 맵과 같은 값)
WHITE = (246, 242, 230, 255)


# ---------------------------------------------------------------- 그림 도우미
def hflip(im):
    out = Img(im.w, im.h)
    out.p = [row[::-1] for row in im.p]
    return out


def pad_to_tiles(im):
    """투명 여백을 잘라내고 16 배수 캔버스에 아래·가운데 맞춤으로 놓는다(밑동이 마지막 타일 행에 오도록)."""
    xs = [x for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    ys = [y for y in range(im.h) for x in range(im.w) if im.p[y][x][3]]
    box = im.crop(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    return pad_canvas(box)


def pad_canvas(im, cw=None, ch=None):
    cw = cw or -(-im.w // 16) * 16
    ch = ch or -(-im.h // 16) * 16
    out = Img(cw, ch)
    out.blit(im, (cw - im.w) // 2, ch - im.h)
    return out


# ---------------------------------------------------------------- 흙길 질감(후보의 dirt_px 를 대체: trans 가장자리 타일도 이 함수를 쓴다)
DIRT_BASE = [(206, 176, 134), (200, 170, 128), (210, 182, 140)]
DIRT_MID, DIRT_DKR = (198, 168, 127), (182, 150, 112)
CHIP_LT, CHIP_DK = (232, 208, 170), (148, 120, 90)
DRY_GRASS, DRY_STEM = (138, 152, 84), (104, 122, 70)


def dirt_px(x, y, v):
    """흙길 한 점(16x16 안 좌표): 큰 얼룩 + 작은 얼룩 + 자갈 알갱이(2x2, 밝은 위·어두운 아래) + 마른 풀 + 밟힌 가로 자국."""
    c = DIRT_BASE[hsh(x // 5, y // 4, v) % 3]
    if hsh(x // 6, y // 5, v + 3) % 8 == 0:
        c = DIRT_MID  # 큰 얼룩
    if hsh(x // 2, y // 2, v + 7) % 11 == 0:
        c = DIRT_MID if hsh(x, y, v) % 2 else (216, 190, 150)  # 작은 얼룩
    if y % 8 == 3 and hsh(x // 7, y // 8, v + 5) % 4 == 0:
        c = (218, 192, 152)  # 밟힌 자국(가로로 길게)
    k = hsh(x // 4, y // 4, v + 9) % 11  # 칸(4x4)마다 확률적으로 자갈 한 알
    if k == 0:
        gx, gy = 4 * (x // 4) + hsh(x // 4, y // 4, v + 1) % 3, 4 * (y // 4) + hsh(x // 4, y // 4, v + 2) % 3
        if (x, y) in ((gx, gy), (gx + 1, gy)):
            c = CHIP_LT
        elif (x, y) in ((gx, gy + 1), (gx + 1, gy + 1)):
            c = CHIP_DK
    if hsh(x, y, v + 13) % 97 == 0:
        c = DRY_GRASS
    elif hsh(x, y - 1, v + 13) % 97 == 0:
        c = DRY_STEM
    elif hsh(x, y, v + 17) % 41 == 0:
        c = DIRT_DKR
    return c + (255,)


# ---------------------------------------------------------------- 자전거길(점선 2px 굵게) — 후보의 bike_top / bike_bot 를 대체
def bike_top(v, dash):
    """윗줄(위쪽 경계석) + 가운데 점선: 아랫줄 맨 아래 2px, 점선 칸은 16px 꽉 채움(칸 건너 하나씩)."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, C.bike_px(x, y, v))
    im.rect(0, 0, 16, 1, (96, 92, 90, 255))
    im.rect(0, 1, 16, 2, (176, 172, 166, 255))
    im.rect(0, 3, 16, 1, (150, 70, 62, 255))
    if dash:
        im.rect(0, 14, 16, 2, WHITE)
    return im


def bike_bot(v):
    """아랫줄: 걷는 길과 가르는 흰 실선 2px + 어두운 경계 2px."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            im.put(x, y, C.bike_px(x, y, v + 4))
    im.rect(0, 12, 16, 2, WHITE)
    im.rect(0, 14, 16, 2, (112, 70, 62, 255))
    return im


def bike_mark():
    """바닥 자전거 그림 24x12(오른쪽을 봄): 바퀴·뼈대 모두 2px 선."""
    im = Img(24, 12)

    def tline(x0, y0, x1, y1):
        C.line(im, x0, y0, x1, y1, WHITE)
        C.line(im, x0 + 1, y0, x1 + 1, y1, WHITE) if abs(y1 - y0) > abs(x1 - x0) else C.line(im, x0, y0 + 1, x1, y1 + 1, WHITE)

    for cx in (5, 18):
        C.ring(im, cx, 7, 4, WHITE)
        C.ring(im, cx, 7, 3, WHITE)
    tline(5, 7, 10, 7)       # 뒷바퀴 축 → 페달 축
    tline(10, 7, 9, 2)       # 안장 기둥
    tline(10, 3, 16, 3)      # 윗관
    tline(10, 7, 16, 3)      # 아랫관
    tline(16, 3, 18, 7)      # 앞포크
    im.rect(7, 1, 5, 2, WHITE)    # 안장
    im.rect(15, 0, 4, 2, WHITE)   # 손잡이
    return im


def arrow_mark():
    """차선 화살표 18x8(오른쪽): 2px 몸통 + 4칸 삼각 머리."""
    im = Img(18, 8)
    im.rect(0, 3, 13, 2, WHITE)
    for i in range(5):
        im.rect(13 + i, i, 1, 8 - 2 * i, WHITE)
    return im


# ---------------------------------------------------------------- 원경: 하늘·다리는 변형마다 조금 다르게(후보 코드의 복사본에 변형 인자)
CLOUDS = [
    ((60, 8, 30), (170, 14, 22), (250, 6, 36), (330, 16, 24), (440, 10, 20)),
    ((30, 14, 24), (120, 6, 34), (210, 16, 22), (340, 8, 30), (420, 15, 26)),
    ((90, 6, 36), (190, 15, 20), (290, 9, 28), (380, 5, 32), (462, 16, 18)),
]
PIERS = [[44, 124, 204, 284, 364, 444], [36, 116, 196, 276, 356, 436], [52, 132, 212, 292, 372, 452]]
REEDS = [[30, 150, 262, 330, 470], [70, 190, 300, 410, 456], [20, 120, 230, 350, 440]]


def sky_layer(v):
    im = Img(480, 64)
    top, hor = (146, 194, 232), (216, 234, 246)
    for y in range(34):
        t = y / 33
        c = tuple(int(top[i] * (1 - t) + hor[i] * t) for i in range(3)) + (255,)
        for x in range(480):
            if hsh(x, y) % 4 == 0 and y % 4 == 3:
                im.put(x, y, tuple(min(255, k + 4) for k in c[:3]) + (255,))
            else:
                im.put(x, y, c)
    for (cx, cy, w) in CLOUDS[v]:
        for dx in range(-w // 2, w // 2):
            hgt = max(1, int(4 * (1 - (abs(dx) / (w / 2)) ** 2) + (hsh(dx, cx) % 2)))
            for dy in range(hgt):
                im.put(cx + dx, cy + dy, (246, 250, 254, 255) if dy < hgt - 1 else (226, 238, 248, 255))
    ph = v * 1.7
    for x in range(480):
        h = 15 + int(5 * math.sin(x / 37.0 + ph) + 3 * math.sin(x / 15.0 + 1.3 + ph) + 2 * math.sin(x / 7.0))
        for y in range(h, 33):
            im.put(x, y, (152, 184, 196, 255) if y > h + 1 else (132, 166, 182, 255))
    return im


def bridge(im, piers):
    """다리(코드): 측면 거더 + 교각 + 난간 + 얇은 아치. 실제 다리 이름·모양을 따르지 않는다."""
    deck_y = 33
    steel, steel_dk, steel_lt = (112, 126, 146, 255), (70, 80, 98, 255), (166, 180, 196, 255)
    im.rect(0, deck_y - 3, 480, 1, steel_dk)
    im.rect(0, deck_y - 2, 480, 1, steel_lt)
    for x in range(2, 480, 6):
        im.rect(x, deck_y - 3, 1, 3, steel_dk)
    im.rect(0, deck_y, 480, 3, steel)
    im.rect(0, deck_y, 480, 1, steel_lt)
    im.rect(0, deck_y + 3, 480, 1, steel_dk)
    for px in piers:
        im.rect(px - 4, deck_y + 4, 8, 17, steel)
        im.rect(px - 4, deck_y + 4, 8, 1, steel_lt)
        im.rect(px - 4, deck_y + 4, 1, 17, steel_lt)
        im.rect(px + 3, deck_y + 4, 1, 17, steel_dk)
        im.rect(px - 5, deck_y + 20, 10, 2, (210, 230, 244, 255))
    for i in range(len(piers) - 1):
        x0, x1 = piers[i] + 4, piers[i + 1] - 4
        mid, wid = (x0 + x1) / 2, (x1 - x0) / 2
        for x in range(x0, x1 + 1):
            t = (x - mid) / wid
            im.rect(x, deck_y + 4 + int(6 * (t * t)), 1, 2, steel_dk)


def far_view(order, flip, v):
    im = sky_layer(v)
    parts = {"a": C.crop_skyline("far_towers_a"), "b": C.crop_skyline("far_towers_b")}
    left, right = parts[order[0]], parts[order[1]]
    if flip:
        left, right = hflip(left), hflip(right)
    im.blit(left, 0, 0)
    im.blit(right, 240, 0)
    for r in (2, 3):
        for c in range(30):
            im.blit(C.water(hsh(c, r, v) % 3, r == 3), c * 16, r * 16)
    im.rect(0, 32, 480, 1, (60, 100, 130, 255))
    bridge(im, PIERS[v])
    C.reeds(im, REEDS[v], 63)
    return im


def is_outline(p):
    return p[3] > 200 and p[0] < 100 and p[1] < 100 and 60 <= p[2] <= 140 and p[2] >= p[0]


def far_windows(im):
    """빌딩 외곽선 쌍(세로 벽 두 줄)을 찾아 그 안에 창문 격자 칸(2x2, 가로·세로 4 간격)을 잡는다. [x0,y0,x1,y1](양끝 포함) 목록."""
    cols = [x for x in range(480) if sum(is_outline(im.p[y][x]) for y in range(18, 29)) >= 8]
    assert len(cols) % 2 == 0, "빌딩 외곽선 열이 짝수여야 합니다"
    out = []
    for l, r in zip(cols[0::2], cols[1::2]):
        mid = (l + r) // 2
        top = next((y for y in range(0, 28) if is_outline(im.p[y][mid])), 8)
        for wy in range(top + 5, 27, 4):
            for wx in range(l + 3, r - 3, 4):
                out.append([wx, wy, wx + 1, wy + 1])
    return out


def windows_ts(tables):
    lines = [
        "// 자동 생성: tools/build_riverside_park.py (R14). 직접 고치지 않는다.",
        "// riverside_park 원경(decor/park_far_v{n}.png, 480x64) 빌딩 창문 칸 [x0,y0,x1,y1](양끝 포함). buildingLights 가 밤 창문 불빛에 쓴다.",
        "export const PARK_FAR_WINDOWS: readonly (readonly (readonly [number, number, number, number])[])[] = [",
    ]
    for t in tables:
        lines.append("  [" + ",".join("[%d,%d,%d,%d]" % tuple(w) for w in t) + "],")
    lines.append("];")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 소품 그림
def prop_images():
    p = {}
    for name, im in (("park_tree_a", C.leafy_tree(0)), ("park_tree_b", C.leafy_tree(1)), ("park_pine", C.pine())):
        p[name] = pad_canvas(im, 48, 64)  # 줄기가 가운데 타일(2번째 열)에 오도록 48폭으로 맞춘다
    p["park_pine"] = pad_canvas(C.pine(), 48, 64)
    p["park_flowerbed_pink"] = C.flowerbed(0)
    p["park_flowerbed_violet"] = C.flowerbed(1)
    p["park_flowerbed_red"] = C.flowerbed(2)
    p["park_hedge"] = C.hedge()
    p["park_pampas"] = pad_canvas(C.pampas(), 16, 32)
    p["park_gym_walker"] = pad_to_tiles(Img.load(CAND / "raw_prop_gym_walker_l_try1.png"))
    p["park_gym_bars"] = pad_to_tiles(Img.load(CAND / "raw_prop_gym_bars_l_try1.png"))
    p["park_pavilion"] = pad_to_tiles(Img.load(CAND / "raw_prop_pavilion_l_try1.png"))
    p["park_bank"] = C.bank_strip()
    p["park_blanket"] = C.blanket()
    p["park_mark_bike"] = bike_mark()
    p["park_mark_bike_l"] = hflip(bike_mark())
    p["park_mark_arrow"] = arrow_mark()
    p["park_mark_arrow_l"] = hflip(arrow_mark())
    return p


FLAT_NAMES = ("park_bank", "park_mark_bike", "park_mark_bike_l", "park_mark_arrow", "park_mark_arrow_l", "park_blanket")
EXISTING = ("streetlight", "bench", "vending", "postbox", "trash_bin", "bike_rack")  # 기존 station 그림(decor/)을 그대로 쓴다
SIZES = {}  # 이름 → (가로 px, 세로 px): prop_images + 기존 그림에서 채운다


def load_sizes(props):
    for n, im in props.items():
        SIZES[n] = (im.w, im.h)
    for n in EXISTING:
        im = Img.load(ASSETS / "decor" / f"{n}.png")
        SIZES[n] = (im.w, im.h)


# ---------------------------------------------------------------- 배치: (이름, 왼쪽 위 칸 x, 밑동(맨 아래 칸) 행, 막을 열 목록 또는 None=가로 전체). 밑동 한 줄만 막는다(ADR-046)
TREE = (1,)  # 48폭 나무·소나무는 가운데 타일(줄기)만 막는다
MID = [  # 흙길 가운데 줄(모든 변형 공통): 벤치 2·가로등 3·자판기·우체통·쓰레기통·자전거 거치대
    ("bench", 6, 11, None), ("bench", 18, 11, None),
    ("streetlight", 1, 12, None), ("streetlight", 12, 12, None), ("streetlight", 27, 12, None),
    ("vending", 25, 12, None), ("trash_bin", 23, 12, None), ("postbox", 26, 12, None), ("bike_rack", 14, 12, None),
]
TOP_LAMPS = [("streetlight", 5, 7, None), ("streetlight", 22, 8, None)]  # 위 잔디밭 가로등 2(밤 불빛)
LAYOUTS = {
    # 후보 목업 그대로: 왼쪽 잔디에 운동기구 2·활엽수, 오른쪽 잔디에 정자·소나무, 위 잔디밭 오른쪽에 돗자리
    "base": TOP_LAMPS + MID + [
        ("park_tree_a", 0, 7, TREE), ("park_pine", 2, 8, TREE), ("park_flowerbed_pink", 5, 8, None),
        ("park_flowerbed_violet", 18, 8, None), ("trash_bin", 21, 8, None), ("park_pine", 23, 8, TREE), ("park_tree_b", 27, 7, TREE),
        ("park_pampas", 19, 5, (0,)), ("park_pampas", 22, 5, (0,)),
        ("park_tree_a", 0, 16, TREE), ("park_gym_walker", 3, 16, None), ("park_gym_bars", 7, 16, None),
        ("park_flowerbed_red", 3, 13, None), ("park_pampas", 9, 13, (0,)), ("park_hedge", 1, 17, None), ("bench", 12, 15, None),
        ("park_pine", 18, 16, TREE), ("park_pavilion", 21, 16, None), ("park_flowerbed_pink", 23, 17, None),
        ("park_tree_b", 27, 16, TREE), ("park_hedge", 26, 17, None), ("park_pampas", 17, 17, (0,)),
    ],
    # 정자가 왼쪽, 운동기구 2가 오른쪽 잔디, 돗자리는 위 잔디밭 왼쪽
    "swap": TOP_LAMPS + MID + [
        ("park_tree_b", 0, 7, TREE), ("park_pine", 2, 8, TREE), ("park_flowerbed_violet", 5, 8, None),
        ("park_flowerbed_red", 18, 8, None), ("trash_bin", 21, 8, None), ("park_pine", 23, 8, TREE), ("park_tree_a", 27, 7, TREE),
        ("park_pampas", 19, 5, (0,)), ("park_pampas", 22, 5, (0,)),
        ("park_tree_b", 0, 16, TREE), ("park_pavilion", 3, 16, None), ("park_pine", 8, 16, TREE),
        ("park_flowerbed_pink", 3, 13, None), ("park_hedge", 1, 17, None), ("bench", 12, 15, None),
        ("park_gym_walker", 21, 16, None), ("park_gym_bars", 25, 16, None), ("park_pine", 18, 16, TREE),
        ("park_flowerbed_pink", 22, 13, None), ("park_pampas", 20, 13, (0,)), ("park_hedge", 26, 17, None), ("park_pampas", 17, 17, (0,)),
    ],
    # 꽃밭·억새·생울타리가 많은 정원 쪽: 운동기구 1, 정자 1
    "garden": TOP_LAMPS + MID + [
        ("park_tree_a", 0, 7, TREE), ("park_hedge", 3, 8, None), ("park_flowerbed_red", 5, 8, None),
        ("park_flowerbed_pink", 18, 8, None), ("park_flowerbed_violet", 20, 8, None), ("park_pine", 23, 8, TREE), ("park_tree_b", 27, 7, TREE),
        ("park_pampas", 19, 5, (0,)), ("park_pampas", 22, 5, (0,)), ("park_pampas", 5, 5, (0,)),
        ("park_tree_b", 0, 16, TREE), ("park_gym_bars", 4, 16, None), ("park_flowerbed_pink", 4, 13, None), ("park_flowerbed_violet", 7, 13, None),
        ("park_hedge", 1, 17, None), ("bench", 12, 15, None),
        ("park_pavilion", 22, 16, None), ("park_pine", 19, 16, TREE), ("park_tree_a", 27, 16, TREE),
        ("park_flowerbed_red", 20, 13, None), ("park_pampas", 20, 17, (0,)), ("park_hedge", 26, 17, None),
    ],
}
# 바닥 그림(깔림): (이름, x px, y px). 자전거길 윗줄(y148~157)에는 화살표→, 아랫줄(y160~171)에는 그림·화살표←. 돗자리는 변형마다 다른 잔디밭 자리
LANE_FLATS = [("park_mark_arrow", 104, 149), ("park_mark_arrow", 392, 149), ("park_mark_bike", 56, 160), ("park_mark_arrow_l", 216, 162), ("park_mark_bike_l", 336, 160)]
FLATS = {
    "base": LANE_FLATS + [("park_blanket", 320, 98)],
    "swap": LANE_FLATS + [("park_blanket", 304, 104)],
    "garden": LANE_FLATS + [("park_blanket", 136, 236)],
}
SPAWN_TILES = [(x, 18) for x in (5, 8, 11, 14, 15, 20, 23, 26)]
BOARD_TILE = (14, 5)
STAND_TILES = [(4, 5), (7, 5), (10, 5), (18, 5), (21, 5), (24, 5)]
PROP_STANDS = ["UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE"]
BILLBOARD_RECT = (362, 2, 116, 36)
PLACE_SIGN_RECT = (7 * 16, 64, 11 * 16, 80)
PLACE_SIGN_BASE_TILES = [(9, 8), (15, 8)]
SIGN_SLOT_TILES = (7, 4, 18, 9)  # 이름판 슬롯 칸 범위 [x0, y0, x1, y1)


def placed(layout):
    """배치표 → [(이름, 왼쪽 위 칸 x, y, 가로 px, 세로 px, 막는 칸 목록)]"""
    out = []
    for name, tx, base, cols in LAYOUTS[layout]:
        w, h = SIZES[name]
        assert w % 16 == 0 and h % 16 == 0, f"{name} 크기 {w}x{h} 가 16 배수가 아님"
        ty = base + 1 - h // 16
        blocked = [(tx + (dx if cols is not None else i), base) for i, dx in enumerate(cols if cols is not None else range(w // 16))]
        out.append((name, tx, ty, w, h, blocked))
    return out


def decor_list(variant):
    layout = next(v[4] for v in RIVERSIDE_PARK_VARIANTS if v[0] == variant)
    return layout, placed(layout)


def check_layout(variant):
    """겹침·이름판 슬롯·스폰 줄·거치대·가장자리를 검사한다(어기면 AssertionError)."""
    layout, items = decor_list(variant)
    taken = {}
    for name, tx, ty, w, h, blocked in items:
        for t in blocked:
            assert t not in taken, f"v{variant}: {name}{t} 가 {taken[t]} 와 밑동 겹침"
            taken[t] = name
        x0, y0, x1, y1 = SIGN_SLOT_TILES
        tw, th = w // 16, h // 16
        assert tx + tw <= x0 or tx >= x1 or ty + th <= y0 or ty >= y1, f"v{variant}: {name} 가 이름판 슬롯과 겹침"
        assert tx >= 0 and tx + tw <= W and ty >= 3, f"v{variant}: {name} 가 화면 밖"
        for (bx, by) in blocked:
            assert 1 <= bx < W - 1 and 5 <= by <= 17, f"v{variant}: {name} 밑동 {(bx, by)} 가 걷는 영역 밖"
    for s in SPAWN_TILES:
        assert s not in taken, f"v{variant}: 스폰 {s} 가 {taken[s]} 에 막힘"
    for s in STAND_TILES + [BOARD_TILE]:
        assert s not in taken, f"v{variant}: 거치대·게시판 {s} 가 {taken[s]} 에 막힘"


# ---------------------------------------------------------------- 바닥
def ground_cells():
    """30x20 칸별 타일 이름(0~3행은 원경에 가려지는 잔디). 규칙은 후보 C.build_ground 와 같다."""
    grid = C.ground_grid()
    names = [["grass0"] * W for _ in range(4)]
    for r in range(4, H):
        row = []
        for c in range(W):
            t, v = grid[r][c], hsh(c, r) % 3
            if t == "D":
                n = f"dirt{v}"
            elif t == "B":
                n = ("bike_top_dash" if (r == 9 and c % 2 == 0) else "bike_top") if r == 9 else ("bike_bot" if c % 2 == 0 else "bike_bot1")
            else:
                def isd(cc, rr):
                    return 0 <= cc < W and 4 <= rr < H and grid[rr][cc] == "D"
                m = (1 if isd(c, r - 1) else 0) | (2 if isd(c + 1, r) else 0) | (4 if isd(c, r + 1) else 0) | (8 if isd(c - 1, r) else 0)
                dg = 0
                if m == 0:
                    dg = (1 if isd(c + 1, r - 1) else 0) | (2 if isd(c + 1, r + 1) else 0) | (4 if isd(c - 1, r + 1) else 0) | (8 if isd(c - 1, r - 1) else 0)
                n = f"grass{v}" if (m == 0 and dg == 0) else f"trans_{m}_{dg}"
            row.append(n)
        names.append(row)
    return names


def tile_images(cells):
    """쓰인 타일만 이름순으로 모은다. trans 타일은 후보 C.trans 를 쓰며(dirt_px 대체 적용), 새 흙길 질감이 가장자리에도 나온다."""
    used = sorted({n for row in cells for n in row})
    tiles = {}
    for n in used:
        if n.startswith("grass"):
            tiles[n] = C.grass(int(n[5:]))
        elif n.startswith("dirt"):
            tiles[n] = C.dirt(int(n[4:]))
        elif n == "bike_top_dash":
            tiles[n] = bike_top(0, True)
        elif n == "bike_top":
            tiles[n] = bike_top(1, False)
        elif n == "bike_bot":
            tiles[n] = bike_bot(0)
        elif n == "bike_bot1":
            tiles[n] = bike_bot(1)
        else:
            _, m, dg = n.split("_")
            tiles[n] = C.trans(int(m), int(dg), 0)
    return used, tiles


def tileset_sheet(used, tiles):
    sheet = Img(16 * len(used), 16)
    for i, n in enumerate(used):
        sheet.blit(tiles[n], i * 16, 0)
    return sheet


# ---------------------------------------------------------------- 맵 JSON
def build_map(variant, used, cells):
    index = {n: i + 1 for i, n in enumerate(used)}
    ground = [index[cells[r][c]] for r in range(H) for c in range(W)]
    layout, items = decor_list(variant)
    collision = []
    for y in range(H):
        for x in range(W):
            # 원경·물(0~3행)과 강둑 석축(4행)·좌우·아래 가장자리는 통행 불가
            collision.append(COLLISION_GID if (x in (0, W - 1) or y == H - 1 or y < 5) else 0)
    for _n, _tx, _ty, _w, _h, blocked in items:
        for bx, by in blocked:
            collision[by * W + bx] = COLLISION_GID
    for tx, ty in PLACE_SIGN_BASE_TILES:
        collision[ty * W + tx] = COLLISION_GID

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
    add(f"park_far_v{variant}", "decor_image", 0, 0, 480, 64)
    add("park_bank", "decor_image", 0, 64, 480, 16)
    for name, px, py in FLATS[layout]:
        add(name, "decor_image", px, py, *SIZES[name])
    for name, tx, ty, w, h, _b in items:
        add(name, "decor_image", tx * 16, ty * 16, w, h)
    add("billboard", "billboard", *BILLBOARD_RECT)
    add("place_sign", "place_sign", *PLACE_SIGN_RECT)  # 차도·bus_lane·crosswalk·taxi_bay 오브젝트는 없다(ADR-088: 버스·택시·신호등이 나오지 않는다)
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
        "tilesets": [{"columns": len(used), "firstgid": 1, "image": "../tiles/park_tiles.png", "imageheight": 16, "imagewidth": 16 * len(used), "margin": 0,
                      "name": "park_tiles", "spacing": 0, "tilecount": len(used), "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": W,
    }


# ---------------------------------------------------------------- 확인용 목업(게임 렌더 순서: 바닥 → 바닥 그림(depth 2) → 그림 아래 y 순)
def mock(variant, props, far, sheet, used, cells):
    index = {n: i for i, n in enumerate(used)}
    scene = Img(480, 320, (0, 0, 0, 255))
    for r in range(H):
        for c in range(W):
            scene.blit(sheet.crop(index[cells[r][c]] * 16, 0, 16, 16), c * 16, r * 16)
    layout, items = decor_list(variant)
    scene.blit(far, 0, 0)
    scene.blit(props["park_bank"], 0, 64)
    for name, px, py in FLATS[layout]:
        scene.blit(props[name], px, py)
    draw = []
    for name, tx, ty, w, h, _b in items:
        img = props.get(name) or Img.load(ASSETS / "decor" / f"{name}.png")
        draw.append((ty * 16 + h, len(draw), img, tx * 16, ty * 16))
    for _d, _i, img, x, y in sorted(draw, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    scene.blit(C.name_sign(), 200 - 64, 144 - 55)
    scene.blit(C.billboard(), 362, 2)
    return scene


def main():
    preview = "--preview" in sys.argv
    C.dirt_px = dirt_px  # 후보 C.dirt / C.trans 가 새 흙길 질감을 쓰도록 바꾼다
    (ASSETS / "decor").mkdir(parents=True, exist_ok=True)
    (ASSETS / "maps").mkdir(parents=True, exist_ok=True)
    (ASSETS / "tiles").mkdir(parents=True, exist_ok=True)
    cells = ground_cells()
    used, tiles = tile_images(cells)
    sheet = tileset_sheet(used, tiles)
    sheet.save(ASSETS / "tiles" / "park_tiles.png")
    props = prop_images()
    load_sizes(props)
    for name, im in props.items():
        im.save(ASSETS / "decor" / f"{name}.png")
    tables = []
    for variant, order, flip, sky, _layout in RIVERSIDE_PARK_VARIANTS:
        check_layout(variant)
        far = far_view(order, flip, sky)
        far.save(ASSETS / "decor" / f"park_far_v{variant}.png")
        tables.append(far_windows(far))
        (ASSETS / "maps" / f"riverside_park_v{variant}.json").write_text(json.dumps(build_map(variant, used, cells), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if preview:
            mock(variant, props, far, sheet, used, cells).scaled(3).save(CAND / f"_final_v{variant}.png")
    WINDOWS_TS.write_text(windows_ts(tables), encoding="utf-8")
    print(f"riverside_park assets written to {ASSETS} ({len(used)} tiles)")


if __name__ == "__main__":
    main()

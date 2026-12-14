#!/usr/bin/env python3
"""T84: 꾸미기 '안경' 4종을 코드로 그린다 (ADR-169-4·5, ADR-170). PixelLab 호출 0회, 결정적.

산출물(남 m·여 f 각각): `client/public/assets/wardrobe/face/{키}_{m|f}.png`(112x128 시트, 모자와 같은 규격)
+ `{키}_{m|f}_sit.png`(16x32). 뒷모습(북쪽 줄)·뒷모습 앉기(`_sit_n`)는 안 그린다(빈 줄 / 파일 없음 → 숨김).
정면은 양쪽 렌즈, 옆모습은 렌즈 한쪽만.

눈 위치는 캐릭터 시트(`characters/{m|f}_0.png`·`_sit.png`)를 한 칸씩 확대해 찾은 값을 아래 표에 굳혔다.
시트를 읽지 않으므로 헤어 후보 작업(T85)이 캐릭터 시트를 바꿔도 이 산출물은 같은 바이트다.

실행: python3 tools/build_glasses.py
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import write_png  # noqa: E402  (8비트 RGBA·필터 0 공용 PNG 쓰기)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "client" / "public" / "assets" / "wardrobe" / "face"
COLS, ROWS, FW, FH = 7, 4, 16, 32  # 시트 7열(대기 + 걷기 6) x 4행(하·좌·우·상)

# 렌즈 모양: 문자 격자. '#' 테·렌즈 본색, 'h' 하이라이트, 'g' 투명 렌즈(옅은 푸른 흰색 반투명 — 눈이 비침), ' ' 없음.
K = (24, 24, 32)  # 둥근 안경·선글라스 검정
BROWN = (116, 68, 34)
PINK = (236, 84, 140)
PINK_HI = (255, 190, 214)
GLINT = (96, 96, 118)
CLEAR = (214, 236, 255, 96)  # 투명 렌즈(알파 96/255)

# 키: (색, 정면 렌즈(한쪽), 옆모습 렌즈(왼쪽 보기 기준, 오른쪽 보기는 뒤집음), 두 렌즈를 잇는 다리 줄 번호 또는 None, 렌즈 윗줄 y 보정)
SHAPES = {
    "glasses_round": ({"#": K, "g": CLEAR}, [".##.", "#gg#", "#gg#", ".##."], [".##", "#g#", "#g#", ".##"], 1, 0),
    "glasses_horn": ({"#": BROWN, "g": CLEAR}, ["####", "#gg#", "#gg#", "####"], ["###", "#g#", "#g#", "###"], 1, 0),
    "glasses_sun": ({"#": K, "h": GLINT}, ["h###", "####", ".##."], ["h##", "###", ".##"], 0, 1),
    "glasses_heart": ({"#": PINK, "h": PINK_HI}, ["#h#", "###", ".#."], ["h##", "###", ".#."], 1, 0),
}

# 정면 렌즈 왼쪽 위 모서리 x: (왼쪽 렌즈, 오른쪽 렌즈) = (LX, RX); 정면 y(렌즈 윗줄) = FRONT_Y[성별] (+ 열별 보정)
FRONT_X = {"round": (3, 9), "heart": (4, 9), "horn": (3, 9), "sun": (3, 9)}
FRONT_Y = {"m": 9, "f": 8}
FRONT_DY = {"m": [0] * 7, "f": [0] * 7}
# 옆모습: 왼쪽 보기 렌즈 왼쪽 위 (x, y), 열별 y 보정. 오른쪽 보기는 같은 y, x는 (SIDE_R 표)
SIDE_L = {"m": (3, 9), "f": (3, 9)}
SIDE_L_DY = {"m": [0, 0, 0, 0, -1, -1, -1], "f": [1, 0, 0, 0, 0, 0, 0]}
SIDE_R = {"m": (9, 9), "f": (9, 9)}
SIDE_R_DY = {"m": [0] * 7, "f": [0] * 7}
# 앉기(앞모습 16x32 1장): 정면 렌즈 y 보정(걷는 정면 기준)
SIT_DY = {"m": 8, "f": 8}


def stamp(px, shape, colors, x0, y0, flip=False):
    for dy, row in enumerate(shape):
        cells = row[::-1] if flip else row
        for dx, ch in enumerate(cells):
            if ch in colors and 0 <= x0 + dx < len(px[0]) and 0 <= y0 + dy < len(px):
                c = colors[ch]
                px[y0 + dy][x0 + dx] = c if len(c) == 4 else c + (255,)


def front(px, key, kind, dy):
    colors, lens, _, bridge, oy = SHAPES[key]
    lx, rx = FRONT_X[key.split("_")[1]]
    y = FRONT_Y[kind] + dy + oy
    w = len(lens[0])
    stamp(px, lens, colors, lx, y)
    stamp(px, lens, colors, rx, y)
    if bridge is not None and rx - (lx + w) > 0:
        by = y + bridge
        for x in range(lx + w, rx):
            px[by][x] = colors["#"] + (255,)


def side(px, key, kind, col, right):
    colors, _, shape, _, oy = SHAPES[key]
    if right:
        x, y = SIDE_R[kind]
        y += SIDE_R_DY[kind][col]
    else:
        x, y = SIDE_L[kind]
        y += SIDE_L_DY[kind][col]
    stamp(px, shape, colors, x, y + oy, flip=right)


def blank(w, h):
    return [[(0, 0, 0, 0)] * w for _ in range(h)]


def sheet(key, kind):
    px = blank(COLS * FW, ROWS * FH)
    for col in range(COLS):
        cell = blank(FW, FH)
        front(cell, key, kind, FRONT_DY[kind][col])
        _paste(px, cell, col * FW, 0)
        for row, right in ((1, False), (2, True)):
            cell = blank(FW, FH)
            side(cell, key, kind, col, right)
            _paste(px, cell, col * FW, row * FH)
    return px


def sit(key, kind):
    px = blank(FW, FH)
    front(px, key, kind, SIT_DY[kind])
    return px


def _paste(dst, src, x0, y0):
    for y, row in enumerate(src):
        for x, p in enumerate(row):
            if p[3]:
                dst[y0 + y][x0 + x] = p


def save(px, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    write_png(path, len(px[0]), len(px), px)


def main():
    for key in SHAPES:
        for kind in "mf":
            save(sheet(key, kind), OUT / f"{key}_{kind}.png")
            save(sit(key, kind), OUT / f"{key}_{kind}_sit.png")
    print(f"wrote {len(SHAPES) * 4} files to {OUT}")


if __name__ == "__main__":
    main()

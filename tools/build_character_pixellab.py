#!/usr/bin/env python3
"""PixelLab 치비 캐릭터(36x36 프레임) 남(m)·여(f) 2종으로 16x32 캐릭터 시트를 종류별 8색씩 만든다 (ADR-040·041, 표준 라이브러리만, 결정적 출력).

원본: 남 tools/third_party/pixellab_chibi24/, 여 tools/third_party/pixellab_chibi24_female/ (rotations 4방향 + walking 방향별 6프레임, 모두 8비트 RGBA).
자르기: 모든 프레임에서 같은 창(가로 10~25, 세로 0~31)을 잘라 16x32로 만든다. 그림이 창 밖으로 나가면 오류.
시트: 112x128, 행 = 하(south)·좌(west)·우(east)·상(north), 열 = 대기(rotations) + 걷기 6(frame_000~005).
8색: 원본의 재킷(머스터드)·바지(남색)·머리(남: 검정, 여: 갈색)를 색상 그룹으로 찾아 명암(밝기 비율)을 유지한 채 색만 바꾼다.
     피부·셔츠(흰색)·외곽선·눈 등은 그대로. 0번은 원본 색 그대로.
앉은 프레임(ADR-048): tools/third_party/pixellab_sit/{m,f}_sit_south.png (44x44 캔버스, 정면 1프레임)에서 창(가로 14~29, 세로 0~31)을 잘라
     16x32로 만들고 같은 8색 규칙으로 재채색한다. 시트(112x128)는 건드리지 않고 별도 파일 {m,f}_{0..7}_sit.png 로 낸다(규격 불변, 로드 키도 분리).
얼굴 도장(T51): 여자 원본 얼굴은 눈·볼 픽셀이 비대칭으로 흩어져 있어 후처리에서 방향별로 다시 찍는다(stamp_face). 정면·좌·우·앉기는 좌우 대칭 2x2 검은자 + 같은 쪽 흰 하이라이트 1px,
     아래 볼터치 1px, 입 2px, 흩어진 진분홍·흰·남색 점은 피부색으로 덮는다. 뒷모습은 그대로. 색은 모두 원본 팔레트 값.
출력: client/public/assets/characters/{m,f}_{0..7}.png (16개) + {m,f}_{0..7}_sit.png (16개)
실행:  python3 tools/build_character_pixellab.py --write      (client/public/assets/characters/ 덮어쓰기)
       python3 tools/build_character_pixellab.py <출력 폴더>  (다른 폴더에 쓰기, 덮어쓰기 아님)
"""
import colorsys
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRCS = {
    "m": ROOT / "tools" / "third_party" / "pixellab_chibi24" / "Idle",
    "f": ROOT / "tools" / "third_party" / "pixellab_chibi24_female" / "Idle",
}
SIT_SRC = ROOT / "tools" / "third_party" / "pixellab_sit"
SIT_WIN_X, SIT_WIN_Y = 14, 0  # 44x44 캔버스에서 창의 왼쪽 위 (그림 x 16~27, y 10~31 → 가로 중앙, 발·엉덩이 쪽이 프레임 아래)
OUT = ROOT / "client" / "public" / "assets" / "characters"

DIRS = ["south", "west", "east", "north"]  # 행 순서: 하·좌·우·상
FRAME_W, FRAME_H = 16, 32
WIN_X, WIN_Y = 10, 0  # 36x36 프레임에서 창의 왼쪽 위 (그림 x 11~24, y 3~30 → 발이 프레임 하단 1px 위)
WALK_FRAMES = 6
COLS = 1 + WALK_FRAMES

# (재킷, 바지, 머리) 목표 색: 회색 포장석·초록 잔디 위에서 구분되게 흩어 놓는다. None = 원본 유지.
# 재킷/바지는 (색상 0~360, 채도 0~1), 머리는 (색상, 채도, 밝기 배율).
VARIANTS = [
    (None, None, None),  # 0 원본: 머스터드 재킷·남색 바지·검은 머리
    ((355, 0.62), (215, 0.15), None),  # 1 빨강 재킷, 회청 바지
    ((205, 0.60), (28, 0.45), (28, 0.55, 1.6)),  # 2 하늘 재킷, 카키 바지, 갈색 머리
    ((275, 0.45), (45, 0.30), None),  # 3 보라 재킷, 베이지 바지
    ((25, 0.80), (185, 0.45), (210, 0.45, 1.4)),  # 4 주황 재킷, 청록 바지, 남색 머리
    ((170, 0.55), (270, 0.40), (8, 0.65, 1.6)),  # 5 청록 재킷, 보라 바지, 적갈색 머리
    ((335, 0.45), (215, 0.35), (45, 0.75, 2.2)),  # 6 분홍 재킷, 남색 바지, 금발
    ((225, 0.70), (45, 0.35), (15, 0.80, 1.7)),  # 7 남색 재킷, 베이지 바지, 붉은 머리
]


# ---------------------------------------------------------------- PNG 입출력

def read_png(path):
    """8비트 RGBA(color type 6) PNG → (w, h, [[(r,g,b,a)...]...]). 필터 0~4 지원."""
    b = path.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", path
    pos, idat, w = 8, b"", 0
    while pos < len(b):
        n = struct.unpack(">I", b[pos:pos + 4])[0]
        tag = b[pos + 4:pos + 8]
        data = b[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", data[:10])
            assert (depth, ctype) == (8, 6), f"{path}: 8비트 RGBA만 지원"
        elif tag == b"IDAT":
            idat += data
        pos += 12 + n
    raw, bpp, stride = zlib.decompress(idat), 4, w * 4
    rows, prev = [], bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        cur = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = cur[i - bpp] if i >= bpp else 0
            up = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                cur[i] = (cur[i] + a) & 255
            elif f == 2:
                cur[i] = (cur[i] + up) & 255
            elif f == 3:
                cur[i] = (cur[i] + (a + up) // 2) & 255
            elif f == 4:
                p = a + up - c
                pa, pb, pc = abs(p - a), abs(p - up), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (up if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 255
        rows.append([tuple(cur[x * 4:x * 4 + 4]) for x in range(w)])
        prev = cur
    return w, h, rows


def write_png(path, width, height, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for px in row:
            raw += bytes(px)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- 색 그룹과 재채색

def hsv(px):
    h, s, v = colorsys.rgb_to_hsv(px[0] / 255, px[1] / 255, px[2] / 255)
    return h * 360, s, v


def group(px, kind, y):
    """'jacket' | 'pants' | 'hair' | None. 피부(색상 ~15°)·흰 셔츠·외곽선·눈은 None. y는 16x32 프레임 안의 행."""
    h, s, v = hsv(px)
    if 30 <= h <= 60 and s >= 0.4:
        return "jacket"
    if 200 <= h <= 250 and s >= 0.3:
        return "pants"
    if kind == "f":  # 여자 머리: 어두운 갈색(색상 0~25° 또는 350°+), 상체 위쪽(신발·손 제외)
        if (h <= 25 or h >= 350) and 0.15 <= s <= 0.65 and 0.12 <= v <= 0.5 and y <= 24:
            return "hair"
        return None
    # 남자 머리: 거의 무채색의 어두운~중간 회색(외곽선 v<0.1보다 밝은 쪽). 외곽선·그림자 검정은 그대로 둔다.
    if s < 0.25 and 0.115 <= v <= 0.45:
        return "hair"
    return None


def recolor(px, spec_for_group, g):
    if spec_for_group is None:
        return px
    h, s, v = hsv(px)
    if g == "hair":
        th, ts, vm = spec_for_group
        r, gg, b = colorsys.hsv_to_rgb(th / 360, ts, min(1.0, v * vm))
    else:
        th, ts = spec_for_group
        # 재킷/바지: 원본의 명암(v)과 채도 비율을 유지한다. 목표 채도 0이면 회백색 계열.
        ns = min(1.0, s / (0.55 if g == "jacket" else 0.6) * ts) if ts > 0 else 0.0
        r, gg, b = colorsys.hsv_to_rgb(th / 360, ns, v)
    return (int(round(r * 255)), int(round(gg * 255)), int(round(b * 255)), px[3])


# ---------------------------------------------------------------- 여자 얼굴 도장 (T51)

SKIN, CHEEK, MOUTH = (252, 209, 187, 255), (246, 188, 181, 255), (209, 101, 92, 255)  # 원본 팔레트 fcd1bb·f6bcb5·d1655c
PUPIL, GLINT = (23, 14, 14, 255), (244, 242, 242, 255)  # 170e0e, f4f2f2
# 얼굴 안에 흩어진 잡티: 진분홍 e84798, 연분홍 ebc4d0·e79299·f39499·fda9a1·ef8b90, 흰 f4f2f2, 회 bbada8, 남색 1a192c·2a2f58, 적갈 742032
NOISE = {(232, 71, 152), (235, 196, 208), (231, 146, 153), (243, 148, 153), (253, 169, 161), (239, 139, 144),
         (244, 242, 242), (187, 173, 168), (26, 25, 44), (42, 47, 88), (116, 32, 50)}
FACE_ROWS = range(3, 16)


def _eye(cell, x, y):
    """2x2 검은자 (x,y)=왼쪽 위, 하이라이트는 왼쪽 위 1px."""
    for yy in (y, y + 1):
        for xx in (x, x + 1):
            cell[yy][xx] = PUPIL
    cell[y][x] = GLINT


def stamp_face(cell, direction, col, kind="walk"):
    """16x32 셀의 얼굴을 다시 찍는다. direction: 0 하·1 좌·2 우·3 상(손대지 않음). kind: walk | sit."""
    if direction == 3:
        return cell
    for y in FACE_ROWS:
        for x in range(2, 14):
            if cell[y][x][:3] in {n[:3] for n in NOISE}:
                cell[y][x] = SKIN
    if kind == "sit":  # 앉기: 정면, 머리가 8px 아래(눈 17~18행), 얼굴 폭이 좁아 입은 가려진다
        for x in (7, 8):
            cell[16][x] = SKIN
        for x in (4, 11):
            cell[17][x] = CHEEK
        _eye(cell, 5, 17)
        _eye(cell, 9, 17)
        for x in (6, 9):
            cell[19][x] = CHEEK
    elif direction == 0:  # 정면: 열 0~6 모두 얼굴 위치가 같다(머리카락만 위아래로 움직임)
        for y in range(9, 14):
            for x in range(5, 11):
                cell[y][x] = SKIN
        for y in range(9, 13):  # 옆머리 쪽 볼의 붉은·남색 잡티
            for x in (4, 11):
                if cell[y][x][:3] in NOISE_CHEEK:
                    cell[y][x] = CHEEK
        _eye(cell, 5, 9)
        _eye(cell, 9, 9)
        for x in (5, 10):
            cell[11][x] = CHEEK
        cell[13][7] = cell[13][8] = MOUTH
    else:  # 옆모습: 보이는 눈 하나. 서쪽 열 0만 머리가 1px 아래, 동쪽은 전 열 같다
        dy = 1 if direction == 1 and col == 0 else 0
        ex = 5 if direction == 1 else 9
        cell[8 + dy][5 if direction == 1 else 10] = SKIN
        _eye(cell, ex, 9 + dy)
        cell[11 + dy][ex] = CHEEK
    return cell


NOISE_CHEEK = {(209, 101, 92)} | {n[:3] for n in NOISE}


# ---------------------------------------------------------------- 시트 조립

def load_frames(kind):
    """[방향][열] → 36x36 행렬 (열 0 = 대기, 1~6 = 걷기)."""
    src = SRCS[kind]
    frames = []
    for d in DIRS:
        row = [read_png(src / "rotations" / f"{d}.png")]
        row += [read_png(src / "animations" / "walking" / d / f"frame_{i:03d}.png") for i in range(WALK_FRAMES)]
        frames.append(row)
    return frames


def crop(frame, label):
    w, h, rows = frame
    assert (w, h) == (36, 36), label
    for y in range(h):
        for x in range(w):
            inside = WIN_X <= x < WIN_X + FRAME_W and WIN_Y <= y < WIN_Y + FRAME_H
            if rows[y][x][3] and not inside:
                raise SystemExit(f"{label}: 불투명 픽셀 ({x},{y})이 16x32 창 밖이라 잘립니다")
    return [[tuple(p) for p in rows[y][WIN_X:WIN_X + FRAME_W]] for y in range(WIN_Y, WIN_Y + FRAME_H)]


def crop_sit(frame, label):
    w, h, rows = frame
    assert (w, h) == (44, 44), label
    for y in range(h):
        for x in range(w):
            inside = SIT_WIN_X <= x < SIT_WIN_X + FRAME_W and SIT_WIN_Y <= y < SIT_WIN_Y + FRAME_H
            if rows[y][x][3] and not inside:
                raise SystemExit(f"{label}: 불투명 픽셀 ({x},{y})이 16x32 창 밖이라 잘립니다")
    return [[tuple(p) for p in rows[y][SIT_WIN_X:SIT_WIN_X + FRAME_W]] for y in range(SIT_WIN_Y, SIT_WIN_Y + FRAME_H)]


def clean_alpha(px):
    """반투명 픽셀은 알파 128 기준으로 완전 불투명/투명으로 정리한다."""
    return px[:3] + (255,) if px[3] >= 128 else (0, 0, 0, 0)


def sheet_rows(frames, kind, variant):
    jacket, pants, hair = VARIANTS[variant]
    spec = {"jacket": jacket, "pants": pants, "hair": hair}
    out = [[] for _ in range(FRAME_H * len(DIRS))]
    for r, d in enumerate(DIRS):
        for c in range(COLS):
            cell = crop(frames[r][c], f"{d}/{c}")
            for y in range(FRAME_H):
                for x in range(FRAME_W):
                    p = clean_alpha(cell[y][x])
                    if p[3]:
                        g = group(p, kind, y)
                        if g:
                            p = recolor(p, spec[g], g)
                    cell[y][x] = p
            if kind == "f":
                stamp_face(cell, r, c)
            for y in range(FRAME_H):
                out[r * FRAME_H + y] += cell[y]
    return out


def recolor_cell(cell, kind, variant):
    jacket, pants, hair = VARIANTS[variant]
    spec = {"jacket": jacket, "pants": pants, "hair": hair}
    for y in range(FRAME_H):
        for x in range(FRAME_W):
            p = clean_alpha(cell[y][x])
            if p[3]:
                g = group(p, kind, y)
                if g:
                    p = recolor(p, spec[g], g)
            cell[y][x] = p
    if kind == "f":
        stamp_face(cell, 0, 0, "sit")
    return cell


def main():
    args = sys.argv[1:]
    if args == ["--write"]:
        out = OUT
    elif len(args) == 1 and not args[0].startswith("-"):
        out = Path(args[0])
    else:
        raise SystemExit(__doc__)
    for kind in SRCS:
        frames = load_frames(kind)
        for v in range(len(VARIANTS)):
            write_png(out / f"{kind}_{v}.png", FRAME_W * COLS, FRAME_H * len(DIRS), sheet_rows(frames, kind, v))
        sit = crop_sit(read_png(SIT_SRC / f"{kind}_sit_south.png"), f"{kind}_sit_south")
        for v in range(len(VARIANTS)):
            write_png(out / f"{kind}_{v}_sit.png", FRAME_W, FRAME_H, recolor_cell([row[:] for row in sit], kind, v))
    print(f"wrote {len(SRCS) * len(VARIANTS)} character sheets ({FRAME_W * COLS}x{FRAME_H * len(DIRS)}) + sit frames ({FRAME_W}x{FRAME_H}) to {out}")


if __name__ == "__main__":
    main()

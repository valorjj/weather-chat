#!/usr/bin/env python3
"""[PixelLab 시트로 대체됨(ADR-040) — 현재 캐릭터는 tools/build_character_pixellab.py가 만든다. 이 스크립트는 --force-overwrite 없이는 기본 폴더를 덮어쓰지 않는다.]

16x32 캐릭터 시트 8종을 Tiny Town 화풍으로 직접 그린 ASCII 도트에서 만든다 (표준 라이브러리만, 결정적 출력).

외부 에셋을 복사하지 않은 자체 제작 도트이며, 외곽선 #3f2631·평면 채색 등 Kenney Tiny Town(CC0) 팔레트 계열을 따른다 (ADR-035).
시트: 48x128, 행 = 하·좌·우·상, 열 = 대기·걷기1·걷기2, 프레임 16x32 (docs/06-assets-2d.md §1).
사람은 프레임 아래쪽 22행(y 10~31)에 그려지고 발이 프레임 맨 아래(y 31)에 닿는다. 위 10행은 투명 여유다.
변형 8가지는 머리·상의·하의 색만 다르다(피부·신발·외곽선 공통). 오른쪽 모습은 왼쪽 모습의 좌우 반전이다.
출력: client/public/assets/characters/character_{0..7}.png  (인자로 출력 폴더를 줄 수 있다)
"""
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "client" / "public" / "assets" / "characters"

FRAME_W, FRAME_H, ART_H = 16, 32, 22
TOP_PAD = FRAME_H - ART_H  # 10

OUTLINE = (0x3F, 0x26, 0x31, 255)
SKIN = (0xF2, 0xBE, 0x94, 255)
SHOE = (0x76, 0x3B, 0x36, 255)  # 소품 팔레트의 어두운 갈색


def shade(rgb, f):
    """f<1 어둡게, f>1 밝게 (결정적 정수 연산)."""
    return tuple(max(0, min(255, int(round(v * f)))) for v in rgb) + (255,)


# (hair, shirt, pants): 회색 포장석·초록 잔디 위에서 서로 구분되게 색상 계열을 흩어 놓는다.
VARIANTS = [
    ((0x76, 0x3B, 0x36), (0xE8, 0x45, 0x37), (0x5A, 0x69, 0x88)),  # 0 빨강 셔츠
    ((0x5C, 0x3F, 0x5B), (0x00, 0x9A, 0xDC), (0x76, 0x3B, 0x36)),  # 1 파랑 셔츠
    ((0xBD, 0x6C, 0x4A), (0xF4, 0xB4, 0x1B), (0x2F, 0x4A, 0x8A)),  # 2 노랑 셔츠
    ((0xF0, 0xD0, 0x6A), (0x8E, 0x5B, 0xC4), (0xC9, 0xA6, 0x6B)),  # 3 보라 셔츠, 금발
    ((0x2F, 0x2F, 0x55), (0xF2, 0x7A, 0x2E), (0x2F, 0x8C, 0x8C)),  # 4 주황 셔츠
    ((0xA3, 0x3E, 0x2E), (0xF4, 0xF1, 0xE8), (0x6B, 0x4E, 0x8E)),  # 5 흰 셔츠
    ((0x8A, 0x5A, 0x3A), (0xF2, 0x8B, 0xB0), (0x3A, 0x4F, 0x66)),  # 6 분홍 셔츠
    ((0xD9, 0x58, 0x2B), (0x2B, 0x3A, 0x8F), (0xC9, 0xC0, 0x7A)),  # 7 남색 셔츠, 붉은 머리
]


def palette(variant):
    hair, shirt, pants = VARIANTS[variant]
    return {
        ".": (0, 0, 0, 0),
        "O": OUTLINE, "k": SKIN, "d": SHOE,
        "h": hair + (255,), "H": shade(hair, 1.25),
        "c": shirt + (255,), "C": shade(shirt, 0.8),
        "p": pants + (255,), "P": shade(pants, 0.8),
    }


# ---- 머리(0~8행) ----
HEAD_DOWN = [
    "....OOOOOOOO....",
    "...OhHHHhhhhO...",
    "...OhHhhhhhhO...",
    "...OhhhhhhhhO...",
    "...OhhkkkkhhO...",
    "...OhkOkkOkhO...",
    "...OhkkkkkkhO...",
    "....OkkkkkkO....",
    ".....OOOOOO.....",
]
HEAD_UP = [
    "....OOOOOOOO....",
    "...OhHHHhhhhO...",
    "...OhHhhhhhhO...",
    "...OhhhhhhhhO...",
    "...OhhhhhhhhO...",
    "...OhhhhhhhhO...",
    "...OhhhhhhhhO...",
    "....OhhhhhhO....",
    ".....OOOOOO.....",
]
HEAD_LEFT = [
    "....OOOOOOOO....",
    "...OhHHHhhhhO...",
    "...OhHhhhhhhO...",
    "...OhhhhhhhhO...",
    "...OkkkhhhhhO...",
    "...OkOkkhhhhO...",
    "...OkkkkhhhhO...",
    "....OkkkhhhO....",
    ".....OOOOOO.....",
]


# ---- 몸통(9~14행) ----
def torso_front(left_hand_up=False, right_hand_up=False):
    """정면/후면: 양옆 팔(어두운 소매 C), 아래 두 행은 손(k). 손이 올라간 쪽은 한 행 위로(걷기 팔 흔들기)."""
    rows = [list(r) for r in (
        "....OccccccO....",
        "...OcCccccCcO...",
        "...OcCccccCcO...",
        "...OcCccccCcO...",
        "...OkCccccCkO...",
        "...OkCccccCkO...",
    )]
    for col, up in ((4, left_hand_up), (11, right_hand_up)):
        if up:
            rows[3][col] = "k"
            rows[5][col] = "c"
    return ["".join(r) for r in rows]


def torso_side(arm):
    """옆모습(왼쪽을 봄): 몸통 가운데 팔(2칸 폭, 시작 인덱스 arm), 5행째가 손."""
    rows = ["....OccccccO...."]
    for i in range(1, 5):
        cells = list("cccccc")
        cells[arm] = cells[arm + 1] = "k" if i == 4 else "C"
        rows.append("....O" + "".join(cells) + "O....")
    rows.append("....OccccccO....")
    return rows


# ---- 다리(15~21행) ----
HIPS = "....OppppppO...."


def legs_front(left_lift, right_lift):
    """정면/후면. 들린 다리는 바지가 한 행 짧아 발이 한 칸 위로 올라간다."""
    def leg(lift, pants_part, row):
        n = 3 if lift else 4  # 바지 행 수, 이어서 신발 1행 + 바닥 외곽선 1행
        if row < n:
            return pants_part
        if row == n:
            return "OddO"
        if row == n + 1:
            return "OOOO"
        return "...."
    rows = [HIPS]
    for r in range(6):
        rows.append("...." + leg(left_lift, "OpPO", r) + leg(right_lift, "OPpO", r) + "....")
    return rows


LEGS_SIDE = {
    0: [
        HIPS,
        "....OppppppO....",
        "....OppppppO....",
        "....OppppppO....",
        "....OppppppO....",
        "...OdddddddO....",
        "...OOOOOOOOO....",
    ],
    1: [  # 큰 보폭
        HIPS,
        "...OpppOOpppO...",
        "...OpppO.OpppO..",
        "..OpppO...OPPPO.",
        "..OpppO...OPPPO.",
        "..OdddO...OdddO.",
        "..OOOOO...OOOOO.",
    ],
    2: [  # 다리가 모이는 자세
        HIPS,
        "....OppppppO....",
        "...OppppOPPPPO..",
        "...OppppOPPPPO..",
        "...OppppOPPPPO..",
        "...OddddOddddO..",
        "...OOOOOOOOOOO..",
    ],
}


def build_frame(direction, column):
    if direction in ("down", "up"):
        head = HEAD_DOWN if direction == "down" else HEAD_UP
        torso = torso_front(left_hand_up=(column == 1), right_hand_up=(column == 2))
        legs = legs_front(left_lift=(column == 1), right_lift=(column == 2))
    else:
        head = HEAD_LEFT
        torso = torso_side({0: 1, 1: 3, 2: 0}[column])
        legs = LEGS_SIDE[column]
    rows = head + torso + legs
    assert len(rows) == ART_H and all(len(r) == FRAME_W for r in rows), (direction, column, [len(r) for r in rows])
    if direction == "right":
        rows = [r[::-1] for r in rows]
    return rows


def sheet_rows(variant):
    pal = palette(variant)
    blank = [(0, 0, 0, 0)] * (FRAME_W * 3)
    out = []
    for direction in ("down", "left", "right", "up"):
        frames = [build_frame(direction, c) for c in range(3)]
        out.extend(blank for _ in range(TOP_PAD))
        for y in range(ART_H):
            out.append([pal[ch] for f in frames for ch in f[y]])
    return out


def write_png(path, width, height, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b, a in row:
            raw += bytes((r, g, b, a))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    args = [a for a in sys.argv[1:] if a != "--force-overwrite"]
    if not args and "--force-overwrite" not in sys.argv:
        raise SystemExit("이 빌더는 PixelLab 시트(ADR-040)로 대체됐다. 기본 폴더를 덮어쓰려면 --force-overwrite, 아니면 출력 폴더를 인자로 준다.")
    out = Path(args[0]) if args else OUT
    for v in range(len(VARIANTS)):
        px = sheet_rows(v)
        assert len(px) == FRAME_H * 4
        write_png(out / f"character_{v}.png", FRAME_W * 3, FRAME_H * 4, px)
    print(f"wrote {len(VARIANTS)} character sheets to {out}")


if __name__ == "__main__":
    main()

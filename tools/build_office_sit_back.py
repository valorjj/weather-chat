#!/usr/bin/env python3
"""T74: 사무실 책상·회의 테이블용 '뒷모습 앉은 그림'(`*_sit_n.png`, 16x32)과 여자 정장 재킷 `top_suit_f` 를 걷기 시트에서 코드로 만든다 (ADR-154). PixelLab 호출 0회.

뒷모습 앉은 그림 = 걷기 시트의 위(북쪽) 대기 프레임의 머리~어깨 위쪽 KEEP 줄을 SHIFT 줄 내려 붙이고 그 아래는 비운다.
(아랫부분은 책상 decor 의 의자 등받이 `office_seat`·`office_meet` 가 그려져 있어 사람이 의자에 파묻혀 앉은 모습이 된다.)
옷 레이어도 같은 변환을 쓰고, 하의는 뒷모습에서 보이지 않으니 빈 그림이다.
여자 정장 `top_suit_f`: 기존 분홍 재킷 `top_blazer_f` 의 모양을 남색 정장 팔레트로 칠한다(흰 블라우스·검은 선·머리색은 그대로).

실행: python3 tools/build_office_sit_back.py   (결정적)
"""
from pathlib import Path

import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_park_candidates import write_png  # noqa: E402  (저장소 공용 PNG 쓰기: 8비트 RGBA·필터 0, 에셋 테스트가 이 형식만 읽는다)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
SHIFT, KEEP = 6, 21
UP_ROW = 3  # 시트 행: 하·좌·우·상
NAVY = [(25, 31, 53), (31, 39, 66), (33, 43, 71), (50, 54, 85), (59, 64, 97)]  # top_suit_m 팔레트(어두움 → 밝음)


def sit_back(sheet: Image.Image) -> Image.Image:
    frame = sheet.convert("RGBA").crop((0, UP_ROW * 32, 16, UP_ROW * 32 + 32))
    out = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
    out.paste(frame.crop((0, 0, 16, KEEP)), (0, SHIFT))
    return out


def is_pink(p) -> bool:
    r, g, b, a = p
    return a > 0 and r >= 190 and r - g >= 28 and r - b >= 8


def recolor_navy(im: Image.Image) -> Image.Image:
    out = im.convert("RGBA").copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            p = px[x, y]
            if is_pink(p):
                lum = (0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]) / 255
                t = min(1.0, max(0.0, (lum - 0.5) / 0.4))
                px[x, y] = NAVY[min(len(NAVY) - 1, int(t * len(NAVY)))] + (p[3],)
    return out


def save(im: Image.Image, path: Path) -> None:
    im = im.convert("RGBA")
    write_png(path, im.width, im.height, [[im.getpixel((x, y)) for x in range(im.width)] for y in range(im.height)])


def main() -> None:
    chars = ASSETS / "characters"
    for kind in "mf":
        for v in range(8):
            save(sit_back(Image.open(chars / f"{kind}_{v}.png")), chars / f"{kind}_{v}_sit_n.png")
    top = ASSETS / "wardrobe" / "top"
    save(recolor_navy(Image.open(top / "top_blazer_f.png")), top / "top_suit_f.png")
    save(recolor_navy(Image.open(top / "top_blazer_f_sit.png")), top / "top_suit_f_sit.png")
    for kind in "mf":
        save(sit_back(Image.open(top / f"top_suit_{kind}.png")), top / f"top_suit_{kind}_sit_n.png")
        save(Image.new("RGBA", (16, 32), (0, 0, 0, 0)), ASSETS / "wardrobe" / "bottom" / f"bottom_slacks_{kind}_sit_n.png")
    print("office sit_n assets written")


if __name__ == "__main__":
    main()

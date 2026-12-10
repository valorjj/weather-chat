"""도심형 차량 신호등 그림 3장(초록·노랑·빨강, 16x32)을 코드로 그린다 (ADR-102, 크레딧 0, 결정적).

가로형 신호등 머리(빨강·노랑·초록이 왼쪽에서 오른쪽) + 짧은 기둥 + 받침. 불이 켜진 램프는 밝은 색과 하이라이트,
꺼진 램프는 어두운 같은 색조. 실제 브랜드·로고 없음. 출력: tools/third_party/pixellab_city/traffic_light{,_y,_r}.png
실행: uv run --with pillow python tools/build_traffic_light.py  (이후 build_pixellab_tiles.py가 decor로 복사)
"""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent / "third_party" / "pixellab_city"
W, H = 16, 32
OUTLINE = (24, 26, 32, 255)
BODY = (58, 64, 74, 255)
BODY_HI = (84, 92, 104, 255)
HOOD = (36, 40, 48, 255)
POLE = (96, 104, 116, 255)
POLE_SH = (62, 68, 78, 255)
LAMPS = {  # (켜짐, 꺼짐, 하이라이트)
    "r": ((236, 64, 52, 255), (88, 34, 34, 255), (255, 190, 170, 255)),
    "y": ((246, 204, 52, 255), (92, 78, 30, 255), (255, 244, 170, 255)),
    "g": ((72, 214, 112, 255), (30, 74, 46, 255), (190, 255, 200, 255)),
}
ORDER = ["r", "y", "g"]
LAMP_X = [1, 6, 11]  # 램프 4x4 (모서리를 깎아 둥글게)


def draw(lit: str) -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = im.load()

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                p[x, y] = c

    # 머리: 외곽선 16x9 (y 2..10), 안쪽 몸체
    rect(0, 2, 15, 10, OUTLINE)
    rect(1, 3, 14, 9, BODY)
    rect(1, 3, 14, 3, BODY_HI)
    for k, lx in zip(ORDER, LAMP_X):
        on, off, hi = LAMPS[k]
        c = on if k == lit else off
        rect(lx, 4, lx + 3, 9, HOOD)  # 램프 둥지(차양 그림자)
        for dy in range(0, 4):
            for dx in range(0, 4):
                if (dx in (0, 3)) and (dy in (0, 3)):
                    continue
                p[lx + dx, 5 + dy] = c
        if k == lit:
            p[lx + 1, 5] = hi  # 빛 반점
    # 기둥 + 이음
    rect(6, 11, 9, 12, OUTLINE)
    rect(7, 11, 8, 12, POLE)
    rect(6, 13, 9, 29, OUTLINE)
    rect(7, 13, 8, 29, POLE)
    rect(8, 13, 8, 29, POLE_SH)
    # 받침
    rect(4, 29, 11, 31, OUTLINE)
    rect(5, 29, 10, 30, POLE)
    rect(5, 30, 10, 30, POLE_SH)
    return im


def main():
    for k, name in (("g", "traffic_light"), ("y", "traffic_light_y"), ("r", "traffic_light_r")):
        draw(k).save(OUT / f"{name}.png")
        print("wrote", name)


if __name__ == "__main__":
    main()

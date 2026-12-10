"""현대형 가로등 그림 1장(16x32)을 코드로 그린다 (T52, ADR-119, 크레딧 0, 결정적).

가는 회색·남색 금속 기둥 + 위에서 오른쪽으로 꺾인 팔 + 납작한 LED 헤드(흰 빛 바). 장식 없는 도시형.
크기(16x32)·밑동(맨 아래 줄 쪽, 충돌 1칸)은 옛 그림과 같다. 밤 불빛 번짐 위치는 client todFx.ts STREETLIGHT_HEAD(11, 6)와 같아야 한다.
출력: tools/third_party/pixellab_city/streetlight.png (이후 build_pixellab_tiles.py가 decor로 복사)
실행: uv run --with pillow python tools/build_streetlight.py
"""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent / "third_party" / "pixellab_city" / "streetlight.png"
W, H = 16, 32
HI = (132, 142, 160, 255)  # 기둥 밝은 쪽
BODY = (88, 98, 118, 255)
SH = (52, 60, 80, 255)  # 기둥 그림자 쪽(짙은 남색)
DARK = (34, 40, 56, 255)  # 헤드 하우징·받침
LED = (248, 251, 255, 255)
LED_SH = (200, 216, 238, 255)


def draw() -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = im.load()

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                p[x, y] = c

    rect(7, 4, 7, 27, HI)  # 기둥 2px: 밝은 쪽 + 그림자 쪽
    rect(8, 4, 8, 27, SH)
    rect(7, 3, 14, 3, BODY)  # 꺾인 팔
    rect(7, 3, 8, 3, HI)
    rect(9, 4, 14, 4, DARK)  # LED 헤드 하우징(납작)
    rect(9, 5, 14, 5, DARK)
    rect(10, 5, 13, 5, LED)  # 흰빛 바
    rect(10, 6, 13, 6, LED_SH)  # 아래로 번지는 빛의 가장자리
    rect(6, 24, 9, 25, DARK)  # 기둥 밑 칼라
    rect(6, 28, 9, 28, SH)  # 받침
    rect(5, 29, 10, 30, DARK)
    rect(5, 29, 10, 29, BODY)
    return im


if __name__ == "__main__":
    draw().save(OUT, optimize=False)
    print("wrote", OUT)

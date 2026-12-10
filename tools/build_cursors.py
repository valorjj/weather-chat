"""픽셀 마우스 커서(T54). 16x16 격자를 코드로 그려 1x(32px)·2x(64px) PNG로 낸다 (결정적, 외부 에셋 없음).

사용: uv run --with pillow python tools/build_cursors.py
출력: client/public/assets/cursors/{arrow,hand}.png, {arrow,hand}@2x.png
핫스팟(CSS px, 32px 기준)은 client/src/ui/cursor.css 와 HOT 이 같아야 한다.
"""
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "client/public/assets/cursors"
OL, CR, AM = (42, 26, 13, 255), (255, 243, 214, 255), (240, 176, 64, 255)  # 갈색 테두리·크림·앰버(오른쪽·아래 그늘)

ARROW = """
X
XX
X.X
X..X
X...X
X....X
X.....X
X......X
X.......X
X........X
X.....XXXXX
X..X..X
X.X X..X
XX  X..X
     X..X
      XX
""".replace("X", "o").replace(".", "c").split("\n")[1:-1]
HAND = """
......oo........
.....occo.......
.....occo.......
.....occo.......
.....occo.......
.....occoooo....
.....occocococo.
..oo.occocococo.
.occoccccccccco.
.occcccccccccco.
..occcccccccccco
..occcccccccccco
...occccccccco..
...occccccccco..
....occccccco...
....ooooooooo...
""".split()
HOT = {"arrow": (1, 1), "hand": (13, 1)}  # 32px 기준 (화살표 끝, 손가락 끝)


def render(rows: list[str]) -> Image.Image:
    rows = [r.replace(" ", ".").ljust(16, ".")[:16] for r in rows[:16]]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == "o":
                px[x, y] = OL
            elif c == "c":
                px[x, y] = CR
    for y, r in enumerate(rows):  # 크림 중 오른쪽·아래가 테두리면 앰버로 (입체감)
        for x, c in enumerate(r):
            if c == "c" and any(
                0 <= x + dx < 16 and 0 <= y + dy < 16 and rows[y + dy][x + dx] == "o" for dx, dy in ((1, 0), (0, 1))
            ):
                px[x, y] = AM
    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("arrow", ARROW), ("hand", HAND)):
        im = render(rows)
        im.resize((32, 32), Image.NEAREST).save(OUT / f"{name}.png", optimize=True)
        im.resize((64, 64), Image.NEAREST).save(OUT / f"{name}@2x.png", optimize=True)
    print("ok", OUT)


if __name__ == "__main__":
    main()

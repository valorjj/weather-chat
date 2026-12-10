"""[비교용 후보, 게임에는 쓰지 않음] 비둘기·고양이 도트 스프라이트를 코드로 그린 옆모습 후보(T58). PixelLab 결과와 비교 시트를 만들려고 남겨 둔다(Pillow, 결정적, 크레딧 0).

한 칸 16x16, 모두 왼쪽을 본 옆모습 한 방향만 그리고 오른쪽은 게임에서 좌우 반전한다.
그림은 채움 색 글자 격자만 적고, 테두리(진한 갈색 1px)는 도구가 투명 칸 중 채움과 상하좌우로 맞닿은 칸에 자동으로 두른다.
출력: tools/third_party/pixellab_animals/code_candidate/{pigeon,cat_*}.png
실행: uv run --with pillow python tools/build_animals.py [--sheet 확대시트.png]
"""
import sys
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent / "third_party" / "pixellab_animals" / "code_candidate"
OL = (38, 27, 30, 255)  # 테두리: 캐릭터의 진한 테두리와 같은 어두운 갈색
CELL = 16


def rgb(h):
    return ((h >> 16) & 255, (h >> 8) & 255, h & 255, 255)


def frame(top, rows):
    """top 행 번호부터 적은 rows 를 16행 16열 격자로 편다(위 빈 행·오른쪽 빈 칸을 채움)."""
    g = ["." * CELL] * top + [r.ljust(CELL, ".") for r in rows]
    g += ["." * CELL] * (CELL - len(g))
    assert len(g) == CELL and all(len(r) == CELL for r in g), (top, rows)
    return g


# ---------------------------------------------------------------- 고양이
# 글자: b 몸 · d 줄무늬/그늘 · w 흰 부분 · p 코 · e 눈
CATS = {
    "cheese": dict(b=rgb(0xF0A94A), d=rgb(0xC9772C), w=rgb(0xFFEBC8), p=rgb(0xF08C8C), e=OL),
    "mackerel": dict(b=rgb(0x8E97A8), d=rgb(0x5C6577), w=rgb(0xD8DCE4), p=rgb(0xF08C8C), e=OL),
    "tuxedo": dict(b=rgb(0x3E4152), d=rgb(0x2C2E3C), w=rgb(0xF2F2F2), p=rgb(0xF08C8C), e=rgb(0xE8C94A)),
}

_TOP = [  # r5~r11: 머리·몸통·꼬리(서 있을 때)
    "..............b.",
    ".............bb.",
    ".b..b........b..",
    ".bbbbb.......b..",
    ".pebbbbbbbbbbb..",
    ".wwbbdbbdbbdbb..",
    "..bbwwwwwwwbb...",
]


def walk_legs(a, b, c):
    return frame(5, _TOP + [a, b, c])


CAT_FRAMES = [
    # 0 서기
    frame(5, _TOP + ["..bb......bb....", "..bb......bb....", "..ww......ww...."]),
    # 1~4 걷기
    frame(5, _TOP + [".bb.b.....b.bb..", ".bb.b.....b.bb..", ".w..w.....w..w.."]),
    frame(5, _TOP + ["..bb......bb....", "..bb......bb....", "..w.......ww...."]),
    frame(5, _TOP + ["..b.bb...bb.b...", "..b.bb...bb.b...", "..w.ww...ww.w..."]),
    frame(5, _TOP + ["..bb......bb....", "..bb......bb....", "..ww......w....."]),
    # 5 앉기, 6 앉아서 꼬리 끝 들기
    frame(6, [
        ".b..b...........",
        ".bbbbb..........",
        ".pebbb..........",
        ".wwbbb..........",
        "..wwbbb.........",
        "..wwbbbb........",
        "..wwbbbbb.......",
        "..wwbbbbbb......",
        "..wwbbbbbbbbbb..",
    ]),
    frame(6, [
        ".b..b...........",
        ".bbbbb..........",
        ".pebbb..........",
        ".wwbbb..........",
        "..wwbbb.........",
        "..wwbbbb.....b..",
        "..wwbbbbb....b..",
        "..wwbbbbbb..bb..",
        "..wwbbbbbbbbb...",
    ]),
    # 7·8 웅크려 자기(숨쉬기: 등이 1px 오르내림)
    frame(11, [
        ".b.b............",
        ".bbbbbbbbbbbb...",
        ".pebbdbbdbbdbb..",
        ".wwwbbbbbbbwwb..",
    ]),
    frame(10, [
        "......bbbb......",
        ".b.b..bbbbbbb...",
        ".bbbbbbbbbbbbb..",
        ".pebbdbbdbbdbb..",
        ".wwwbbbbbbbwwb..",
    ]),
    # 9·10 그루밍(앞발을 입에 댔다 뗐다)
    frame(6, [
        ".b..b...........",
        ".bbbbb..........",
        ".pebbb..........",
        ".wwwbb..........",
        "..wwbbb.........",
        "..wwbbbb........",
        "..wwbbbbb.......",
        "..wwbbbbbb......",
        "..wwbbbbbbbbbb..",
    ]),
    frame(6, [
        ".b..b...........",
        ".bbbbb..........",
        ".pebbb..........",
        "..wbbb..........",
        "..wwbbb.........",
        "..wwbbbb........",
        "..wwbbbbb.......",
        "..wwbbbbbb......",
        "..wwbbbbbbbbbb..",
    ]),
]
CAT_NAMES = ["stand", "walk1", "walk2", "walk3", "walk4", "sit", "sit_tail", "sleep_a", "sleep_b", "groom_a", "groom_b"]

# ---------------------------------------------------------------- 비둘기
# 글자: g 몸 · l 밝은 등/배 · d 날개 띠/꼬리 끝 · s 초록 광택 · v 보라 광택 · k 부리 · e 눈 · f 발
PIGEON_PAL = dict(
    g=rgb(0x98A2B6), l=rgb(0xC6CCD8), d=rgb(0x5A6278), s=rgb(0x4FB58A), v=rgb(0x9A6AC8),
    k=rgb(0xD9B878), e=rgb(0xFF8A28), f=rgb(0xE2706E),
)
_P_BODY = [  # r8~r12: 서 있을 때 목 아래 몸통
    "...gsvgg........",
    "...gsvgggggg....",
    "....gglllggdd...",
    "....ggllllddd...",
    ".....gggllgd....",
]
PIGEON_FRAMES = [
    # 0 서기
    frame(6, ["....ggg.........", "..kggegg........"] + _P_BODY + [".......f.f......", "......ff.ff....."]),
    # 1~3 걷기(발 엇갈림 + 머리 까딱)
    frame(6, ["....ggg.........", "..kggegg........"] + _P_BODY + ["......f...f.....", ".....ff..ff....."]),
    frame(6, ["...ggg..........", ".kggegg........."] + _P_BODY + [".......ff.......", "......ff.f......"]),
    frame(6, ["....ggg.........", "..kggegg........"] + _P_BODY + ["........ff......", ".......ff.f....."]),
    # 4·5 쪼기(머리가 땅 쪽으로)
    frame(7, [
        "......ggg.......",
        ".....ggegg......",
        "..k.gsvgggggg...",
        "..kgsvgglllggdd.",
        "..gggglllllddd..",
        "....ggglllgd....",
        ".......f.f......",
        "......ff.ff.....",
    ]),
    frame(7, [
        "......gg........",
        "..k...ggegg.....",
        "..kgsvggggggg...",
        "...ggglllllgdd..",
        "....ggllllddd...",
        ".....gggllgd....",
        ".......f.f......",
        "......ff.ff.....",
    ]),
    # 6~8 날기(날개 위·아래·중간)
    frame(3, [
        ".........dd.....",
        "........dldd....",
        ".......dllld....",
        "......dllgld....",
        "..kggeggggggd...",
        "...gsvgglllgdd..",
        "....ggglllgdd...",
        ".....ggggd.d....",
    ]),
    frame(5, [
        "................",
        "................",
        "..kggegggg......",
        "...gsvgglllgdd..",
        "....gglllllldd..",
        ".....lllllllld..",
        "......dlllld....",
        ".......dddd.....",
    ]),
    frame(4, [
        "................",
        "................",
        "..kggegg........",
        "...gsvgggllld...",
        "....gglllllldd..",
        ".....ggllllld...",
        "......ddddd.....",
    ]),
]
PIGEON_NAMES = ["stand", "walk1", "walk2", "walk3", "peck1", "peck2", "fly1", "fly2", "fly3"]


def render(grid, pal):
    im = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = pal[ch]
    src = [[row[x] != "." for x in range(CELL)] for row in grid]
    for y in range(CELL):
        for x in range(CELL):
            if src[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < CELL and 0 <= ny < CELL and src[ny][nx]:
                    px[x, y] = OL
                    break
    return im


def sheet(frames, pal):
    out = Image.new("RGBA", (CELL * len(frames), CELL), (0, 0, 0, 0))
    for i, g in enumerate(frames):
        out.paste(render(g, pal), (i * CELL, 0))
    return out


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = {"pigeon": sheet(PIGEON_FRAMES, PIGEON_PAL)}
    for name, pal in CATS.items():
        sheets[f"cat_{name}"] = sheet(CAT_FRAMES, pal)
    for name, im in sheets.items():
        im.save(OUT / f"{name}.png", optimize=False)
    return sheets


def preview(sheets, path, zoom=8):
    rows = list(sheets.values())
    w = max(s.width for s in rows)
    big = Image.new("RGBA", (w * zoom, len(rows) * CELL * zoom), (118, 124, 118, 255))
    for i, s in enumerate(rows):
        big.alpha_composite(s.resize((s.width * zoom, s.height * zoom), Image.NEAREST), (0, i * CELL * zoom))
    big.save(path)


if __name__ == "__main__":
    made = build()
    for n in made:
        print("wrote", OUT / f"{n}.png")
    if "--sheet" in sys.argv:
        preview(made, sys.argv[sys.argv.index("--sheet") + 1])

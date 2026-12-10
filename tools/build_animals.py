"""비둘기·고양이 스프라이트시트(T58, ADR-131 2단계). PixelLab 원본 프레임(`tools/third_party/pixellab_animals/{cat,pigeon}/`)을
같은 크기의 칸으로 잘라 시트 4장으로 조립한다(Pillow, 결정적, 호출 없음). 원본은 `build_animals_pixellab.py pull` 로 받는다.

처리: 바닥 그림자(칙칙한 보라 회색)와 3픽셀 미만 잡티를 지우고, 그룹마다 '캔버스 가로 중앙·그룹 맨 아래 픽셀'을 칸의 가로 중앙·맨 아래줄에 맞춘다(발 위치가 프레임마다 흔들리지 않게).
고양이 털색 3종(cheese 원본 · mackerel 회색 · tuxedo 검정+흰색)은 주황 몸 픽셀의 색상·채도·밝기만 바꾸는 팔레트 교체다(흰 부분·분홍·테두리는 그대로).
시트 배치(열 = 프레임 4, 행 = 아래 ROWS): client/src/assets/manifest.ts 의 ANIMAL 상수와 같아야 한다.
실행: uv run --with pillow python tools/build_animals.py [--sheet 확대시트.png]
"""
import colorsys
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "third_party" / "pixellab_animals"
OUT = ROOT.parent / "client" / "public" / "assets" / "animals"
COLS = 4
DIRS = ["south", "west", "east", "north"]  # 하·좌·우·상


def frames_of(root: Path, prefix: str, d: str):
    """애니메이션 폴더(이름이 prefix 로 시작)의 방향 d 프레임들을 번호순으로"""
    folder = next(p for p in sorted(root.iterdir()) if p.is_dir() and p.name.startswith(prefix))
    return [Image.open(f).convert("RGBA") for f in sorted((folder / d).glob("*.png"), key=lambda f: int(f.stem))]


def rot(root: Path, d: str):
    return Image.open(root / "rotations" / f"{d}.png").convert("RGBA")


def clean(im: Image.Image) -> Image.Image:
    """바닥 그림자와 3픽셀 미만 잡티를 지운다"""
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if 0.78 <= hh <= 0.95 and s < 0.3 and 0.2 < v < 0.52:  # 그림자: 칙칙한 보라 회색
                px[x, y] = (0, 0, 0, 0)
    seen = set()
    for y in range(h):
        for x in range(w):
            if px[x, y][3] == 0 or (x, y) in seen:
                continue
            comp, stack = [], [(x, y)]
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                comp.append((cx, cy))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny][3] != 0:
                            seen.add((nx, ny))
                            stack.append((nx, ny))
            if len(comp) < 4:
                for cx, cy in comp:
                    px[cx, cy] = (0, 0, 0, 0)
    return im


def bbox(im):
    return im.getchannel("A").getbbox()


def place(groups):
    """groups: 행 목록, 각 행은 프레임 목록. 칸 크기와 각 프레임의 (dx, dy)를 정해 시트 이미지를 만든다"""
    left = right = top = 0
    info = []
    for row in groups:
        bs = [bbox(f) for f in row]
        bottom = max(b[3] for b in bs)
        cx = row[0].width / 2
        for f, b in zip(row, bs):
            left = max(left, cx - b[0])
            right = max(right, b[2] - cx)
            top = max(top, bottom - b[1])
        info.append((bottom, cx))
    cw = int(2 * max(left, right) + 1.999)
    cw += cw % 2
    ch = int(top + 1.999)
    sheet = Image.new("RGBA", (cw * COLS, ch * len(groups)), (0, 0, 0, 0))
    for r, (row, (bottom, cx)) in enumerate(zip(groups, info)):
        for c, f in enumerate(row):
            sheet.alpha_composite(f, (c * cw + int(round(cw / 2 - cx)), r * ch + ch - bottom))
    return sheet, cw, ch


def recolor(im: Image.Image, hue, sat, vmul):
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if 12 / 360 <= h <= 52 / 360 and s > 0.38 and v > 0.5:
                nr, ng, nb = colorsys.hsv_to_rgb(hue / 360, sat, min(1.0, v * vmul))
                px[x, y] = (round(nr * 255), round(ng * 255), round(nb * 255), a)
    return out


CAT_COATS = {"cheese": None, "mackerel": (215, 0.10, 0.80), "tuxedo": (240, 0.16, 0.42)}


PIGEON_SCALE = 0.6  # 사용자: "60%로 줄이기" — 사람 키의 약 1/5, 고양이보다 작게


def shrink(im: Image.Image, k: float = PIGEON_SCALE) -> Image.Image:
    """도트 축소: 알파 가중 BOX 평균 → 알파 이진화 → 원본 팔레트의 가장 가까운 색으로 맞춰 흐림을 없앤다"""
    w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
    pal = sorted({px[:3] for px in im.getdata() if px[3] >= 128})
    pre = Image.new("RGBA", im.size)
    src, dst = im.load(), pre.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = src[x, y]
            dst[x, y] = (r * a // 255, g * a // 255, b * a // 255, a)
    small = pre.resize((w, h), Image.BOX)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sp, op = small.load(), out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = sp[x, y]
            if a < 110 or not pal:
                continue
            r, g, b = (r * 255 // a, g * 255 // a, b * 255 // a)
            op[x, y] = (*min(pal, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2), 255)
    return out


def build():
    cat, pig = SRC / "cat", SRC / "pigeon"
    # 고양이 행: 걷기 하·좌·우·상 · 서기 하·좌·우·상 · 앉아서 꼬리(왼쪽) · 웅크려 자기(왼쪽) · 그루밍(왼쪽)
    rows = [[clean(f) for f in frames_of(cat, "walk-4-frames", d)] for d in DIRS]
    rows.append([clean(rot(cat, d)) for d in DIRS])
    rows.append([clean(f) for f in frames_of(cat, "custom-sits down", "west")])
    rows.append([clean(f) for f in frames_of(cat, "custom-lies down", "west")])
    rows.append([clean(f) for f in frames_of(cat, "custom-sits upright", "west")])
    cat_sheet, cw, ch = place(rows)
    # 비둘기 행: 서기 · 걷기 하·좌·우(좌 좌우 반전)·상 · 쪼기(왼쪽) · 날기(왼쪽)
    walk_l = [clean(f) for f in frames_of(pig, "custom-walks forward", "west")]
    fly = [clean(f) for f in frames_of(pig, FLY_PREFIX, "west")][FLY_FROM:FLY_FROM + COLS]
    prow = [[clean(rot(pig, d)) for d in DIRS],
            [clean(f) for f in frames_of(pig, "custom-walks toward", "south")], walk_l,
            [f.transpose(Image.FLIP_LEFT_RIGHT) for f in walk_l],
            [clean(f) for f in frames_of(pig, "custom-walks away", "north")],
            [clean(f) for f in frames_of(pig, "custom-pecks", "west")], fly]
    prow = [[shrink(f) for f in row] for row in prow]
    pig_sheet, pw, ph = place(prow)
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"pigeon": pig_sheet}
    for name, spec in CAT_COATS.items():
        out[f"cat_{name}"] = cat_sheet if spec is None else recolor(cat_sheet, *spec)
    for n, im in out.items():
        im.save(OUT / f"{n}.png", optimize=False)
    print(f"cat cell {cw}x{ch} rows {len(rows)} | pigeon cell {pw}x{ph} rows {len(prow)}")
    return out


FLY_PREFIX, FLY_FROM = "custom-takes", 0


def preview(sheets, path, zoom=6):
    w = max(s.width for s in sheets.values())
    big = Image.new("RGBA", (w * zoom, sum(s.height for s in sheets.values()) * zoom), (118, 124, 118, 255))
    y = 0
    for s in sheets.values():
        big.alpha_composite(s.resize((s.width * zoom, s.height * zoom), Image.NEAREST), (0, y))
        y += s.height * zoom
    big.save(path)


if __name__ == "__main__":
    made = build()
    if "--sheet" in sys.argv:
        preview(made, sys.argv[sys.argv.index("--sheet") + 1])

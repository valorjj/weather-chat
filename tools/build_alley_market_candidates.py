#!/usr/bin/env python3
"""R11: alley_market(주택가 골목·시장) 후보 조립 — 코드로 그리는 것(바닥·발밑 띠·전봇대·좌판 차양·화분·상자)과 PixelLab 외벽을 합쳐
30x20 목업(3배 확대 1440x960)과 확인 시트를 만든다. 표준 라이브러리만, 결정적 출력. 게임 에셋 폴더는 건드리지 않는다.

실행: python3 tools/build_alley_market_candidates.py
입력: tools/third_party/alley_market_candidates/raw_*_try*.png (PixelLab 원본, build_alley_market_pixellab.py가 만듦),
      tools/third_party/pixellab_city/ (기존 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대·가로수), street_candidates/skyline_2_480x32.png
출력: tools/third_party/alley_market_candidates/ 안의 facade_*.png, facade_row_480x48.png, ground_tiles.png, prop_*.png,
      _mock_alley_market.png, _sheet_facades.png, _sheet_props.png, layout.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pixellab_tiles import read_png, write_png  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "alley_market_candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
STREET = CITY / "street_candidates"
T = (0, 0, 0, 0)
OUTLINE = (40, 30, 48, 255)

# 사용할 PixelLab 시도 번호(재생성하면 여기를 바꾼다)
RAW = {"facade_market": 1, "facade_house": 1, "facade_hardware": 1}
RAW_PROP = {"prop_stall_fruit": 1, "prop_cart_snack": 1}
FACADE_ORDER = ("facade_market", "facade_hardware", "facade_house")  # 오른쪽 끝 전광판 자리(116x36)가 창문 줄만 덮도록 주택을 오른쪽에


def hsh(*a):
    h = 2166136261
    for v in a:
        h = ((h ^ (v & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    return (h * 1274126177) & 0xFFFFFFFF


class Img:
    def __init__(self, w, h, fill=T):
        self.w, self.h = w, h
        self.p = [[fill] * w for _ in range(h)]

    @classmethod
    def load(cls, path):
        px = read_png(Path(path).read_bytes(), size=None)
        im = cls(len(px[0]), len(px))
        im.p = [[tuple(c) for c in r] for r in px]
        return im

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, c)

    def box(self, x, y, w, h, fill, edge=OUTLINE):
        self.rect(x, y, w, h, edge)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)

    def blit(self, src, x, y):
        for sy in range(src.h):
            for sx in range(src.w):
                c = src.p[sy][sx]
                if c[3] == 0:
                    continue
                if c[3] == 255:
                    self.put(x + sx, y + sy, c)
                else:
                    d = self.p[y + sy][x + sx] if 0 <= x + sx < self.w and 0 <= y + sy < self.h else T
                    a = c[3] / 255
                    self.put(x + sx, y + sy, tuple(int(c[i] * a + d[i] * (1 - a)) for i in range(3)) + (255,))

    def crop(self, x, y, w, h):
        im = Img(w, h)
        im.p = [r[x:x + w] for r in self.p[y:y + h]]
        return im

    def scaled(self, k, bg=None):
        out = Img(self.w * k, self.h * k)
        for y in range(self.h):
            row = []
            for x in range(self.w):
                c = self.p[y][x]
                if bg and c[3] < 255:
                    a = c[3] / 255
                    c = tuple(int(c[i] * a + bg[i] * (1 - a)) for i in range(3)) + (255,)
                row += [c] * k
            for j in range(k):
                out.p[y * k + j] = row[:]
        return out

    def save(self, path):
        write_png(Path(path), self.w, self.h, self.p)


# ---------------------------------------------------------------- 3x5 숫자·글자(자리 표시용)
FONT = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001",
    "5": "111100111001111", "6": "111100111101111", "7": "111001001001001", "8": "111101111101111", "9": "111101111001111",
    "C": "111100100100111", "G": "111100101101111", "A": "111101111101101", "N": "110101101101101", "M": "101111111101101",
    "U": "101101101101111", "-": "000000111000000", "°": "111101111000000", " ": "000000000000000",
}


def text(im, s, x, y, c, k=1):
    for ch in s:
        g = FONT[ch]
        for i, v in enumerate(g):
            if v == "1":
                im.rect(x + (i % 3) * k, y + (i // 3) * k, k, k, c)
        x += 4 * k


# ---------------------------------------------------------------- 바닥 타일(16x16)
def paver(v):
    """골목 시장길: 붉은 갈색 벽돌 포장(8x4 벽돌, 줄눈 엇갈림). v = 변형 0~2."""
    im = Img(16, 16)
    base = [(176, 140, 116), (170, 134, 112), (182, 146, 120)]
    for y in range(16):
        row = y // 4
        off = (row % 2) * 4
        for x in range(16):
            bx = ((x + off) % 16) // 8
            c = base[(hsh(bx, row, v) % 3)]
            if y % 4 == 3 or (x + off) % 8 == 7:
                c = (146, 112, 94)
            im.put(x, y, c + (255,))
    return im


def slab(v):
    """아래쪽 골목: 연회색 시멘트 블록(16칸 줄눈 + 점 얼룩)."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            c = (176, 172, 160)
            if x == 15 or y == 15:
                c = (138, 134, 126)
            elif (hsh(x, y, v) % 23) == 0:
                c = (164, 160, 148)
            elif (hsh(x, y, v + 9) % 31) == 0:
                c = (188, 184, 172)
            im.put(x, y, c + (255,))
    return im


def gutter():
    """두 바닥 사이 배수로 줄: 철 덮개 + 가로 홈."""
    im = Img(16, 16)
    for y in range(16):
        for x in range(16):
            c = (176, 172, 160, 255)
            if x == 15 or y == 15:
                c = (138, 134, 126, 255)
            im.put(x, y, c)
    im.rect(0, 5, 16, 6, (84, 82, 86, 255))
    im.rect(0, 6, 16, 4, (112, 110, 114, 255))
    for x in range(1, 16, 3):
        im.rect(x, 7, 2, 2, (60, 58, 64, 255))
    return im


# ---------------------------------------------------------------- 발밑 띠(480x16: 윗줄 8px만, 아래는 투명)
def foot_strip():
    im = Img(480, 16)
    for x in range(480):
        for y in range(8):
            c = [(120, 104, 96), (178, 160, 140), (162, 144, 124), (110, 92, 84), (96, 80, 76), (96, 80, 76), (96, 80, 76), (96, 80, 76)][y]
            im.put(x, y, c + (255,))
    # 화단 턱 + 작은 풀 (48px마다)
    for x in range(20, 480, 96):
        im.rect(x, 2, 12, 3, (76, 120, 70, 255))
        im.rect(x + 2, 1, 3, 1, (96, 148, 84, 255))
        im.rect(x + 7, 1, 3, 1, (96, 148, 84, 255))
    return im


# ---------------------------------------------------------------- 소품 (코드)
def pole():
    """전봇대 16x64: 콘크리트 기둥 + 가로대 2개 + 애자 + 늘어진 전선."""
    im = Img(16, 64)
    im.rect(6, 4, 4, 60, OUTLINE)
    im.rect(7, 4, 2, 60, (150, 146, 138, 255))
    im.rect(7, 4, 1, 60, (176, 172, 162, 255))
    for y in (10, 22):
        im.rect(0, y, 16, 3, OUTLINE)
        im.rect(1, y + 1, 14, 1, (110, 82, 62, 255))
        for x in (2, 6, 12):
            im.rect(x, y - 3, 2, 3, (70, 130, 120, 255))
            im.put(x, y - 4, OUTLINE)
    im.rect(5, 34, 6, 7, OUTLINE)  # 작은 변압기 상자
    im.rect(6, 35, 4, 5, (96, 106, 112, 255))
    im.rect(5, 62, 6, 2, (96, 90, 84, 255))
    for y in range(40, 56, 4):  # 올라가는 발판 못
        im.rect(4, y, 2, 1, (60, 56, 56, 255))
    for y in range(4, 64, 6):  # 접지 줄 흔적
        im.put(9, y, (120, 116, 108, 255))
    return im


def recolor_awning(src, target):
    """PixelLab 좌판(빨강·흰 차양)의 차양 줄(위 14행)만 초록/파랑으로 바꾼다(코드, 크레딧 0). 과일 색은 건드리지 않는다."""
    im = Img(src.w, src.h)
    for y in range(src.h):
        for x in range(src.w):
            r, g, b, a = src.p[y][x]
            if y < 14 and a and r > g + 30 and r > b + 30:
                r, g, b = {"green": (g * 0 + int(r * 0.35), int(r * 0.75), int(r * 0.42)), "blue": (int(r * 0.3), int(r * 0.5), int(r * 0.95))}[target]
            im.p[y][x] = (min(255, r), min(255, g), min(255, b), a)
    return im


def pot(kind=0):
    """화분 16x16: 테라코타 화분 + 풀(0) / 꽃(1) / 큰 잎(2)."""
    im = Img(16, 16)
    im.rect(4, 9, 8, 7, OUTLINE)
    im.rect(5, 10, 6, 5, (196, 108, 72, 255))
    im.rect(5, 10, 6, 1, (222, 134, 92, 255))
    im.rect(10, 11, 1, 4, (150, 78, 54, 255))
    leaf = [(76, 150, 78, 255), (96, 168, 88, 255)]
    if kind == 0:
        for (x, y) in [(5, 5), (7, 3), (9, 5), (6, 7), (8, 6), (10, 7)]:
            im.rect(x, y, 2, 3, OUTLINE); im.rect(x, y, 2, 2, leaf[(x + y) % 2])
    elif kind == 1:
        im.rect(7, 5, 2, 5, (60, 120, 66, 255))
        for (x, y, c) in [(5, 3, (240, 90, 120, 255)), (8, 2, (250, 214, 80, 255)), (10, 5, (240, 90, 120, 255)), (4, 6, (250, 214, 80, 255))]:
            im.rect(x - 1, y - 1, 4, 4, OUTLINE); im.rect(x, y, 2, 2, c)
    else:
        for (x, y) in [(3, 6), (6, 2), (9, 6), (6, 5)]:
            im.rect(x, y, 4, 4, OUTLINE); im.rect(x + 1, y + 1, 2, 2, leaf[(x + y) % 2])
    return im


def pot_row():
    """화분 줄 32x16(화분 2개 나란히)."""
    im = Img(32, 16)
    im.blit(pot(1), 0, 0); im.blit(pot(0), 15, 0)
    return im


def crates():
    """과일 상자 더미 16x16: 상자 3개(2+1) + 귤색 과일."""
    im = Img(16, 16)
    for (x, y) in [(0, 9), (8, 9), (4, 2)]:
        im.rect(x, y, 8, 7, OUTLINE); im.rect(x + 1, y + 1, 6, 5, (188, 138, 88, 255))
        im.rect(x + 1, y + 3, 6, 1, (140, 96, 64, 255))
        im.rect(x + 1, y + 1, 6, 1, [(244, 150, 40, 255), (222, 60, 52, 255), (120, 180, 70, 255)][(x + y) % 3])
    return im


def stool():
    """플라스틱 의자 16x16(좌판 옆)."""
    im = Img(16, 16)
    im.rect(4, 4, 8, 4, OUTLINE); im.rect(5, 5, 6, 2, (70, 120, 190, 255))
    for x in (4, 11):
        im.rect(x, 8, 1, 7, OUTLINE)
    im.rect(5, 8, 6, 2, (50, 90, 150, 255))
    return im


# ---------------------------------------------------------------- 외벽 정리(투명 벽 채우기)
def fill_brick(im):
    base = [(168, 92, 74), (176, 100, 80), (160, 86, 70)]
    for y in range(im.h):
        row = y // 4
        off = (row % 2) * 4
        for x in range(im.w):
            if im.p[y][x][3] < 255:
                c = base[hsh((x + off) // 8, row) % 3]
                if y % 4 == 3 or (x + off) % 8 == 7:
                    c = (132, 70, 58)
                im.p[y][x] = c + (255,)


def fill_tile(im):
    for y in range(im.h):
        for x in range(im.w):
            if im.p[y][x][3] < 255:
                c = (204, 190, 160) if (x % 8 and y % 8) else (176, 160, 134)
                im.p[y][x] = c + (255,)


def fill_dark(im):
    for y in range(im.h):
        for x in range(im.w):
            if im.p[y][x][3] < 255:
                im.p[y][x] = (60, 46, 52, 255)


def facades():
    out = {}
    for name, filler in (("facade_market", fill_dark), ("facade_house", fill_brick), ("facade_hardware", fill_tile)):
        im = Img.load(OUT / f"raw_{name}_try{RAW[name]}.png")
        filler(im)
        out[name] = im
    return out


# ---------------------------------------------------------------- 맵
GX0, GY0 = 0, 80  # 바닥 시작(5행)


def build_ground():
    tiles = [paver(0), paver(1), paver(2), slab(0), slab(1), slab(2), gutter()]
    sheet = Img(16 * len(tiles), 16)
    for i, t in enumerate(tiles):
        sheet.blit(t, i * 16, 0)
    g = Img(480, 320)
    for r in range(4, 20):
        for c in range(30):
            if r <= 11:
                t = tiles[hsh(c, r) % 3]
            elif r == 12:
                t = tiles[6]
            else:
                t = tiles[3 + hsh(c, r) % 3]
            g.blit(t, c * 16, r * 16)
    return sheet, g


def billboard():
    im = Img(116, 36)
    im.box(0, 0, 116, 36, (30, 34, 44, 255), (16, 18, 24, 255))
    im.rect(3, 3, 110, 30, (22, 26, 34, 255))
    text(im, "24°C", 10, 9, (255, 176, 40, 255), 4)
    return im


def name_sign():
    """파란 도로 표지판 자리 표시(ADR-103: 128x45 면 + 기둥 10 = 55). 글자는 3x5 임시 영문, 실제는 갈무리 한글."""
    im = Img(128, 55)
    for x in (24, 100):
        im.rect(x, 40, 4, 15, (70, 70, 78, 255)); im.rect(x, 40, 1, 15, (110, 110, 118, 255))
    im.rect(0, 0, 128, 45, OUTLINE)
    im.rect(1, 1, 126, 43, (255, 255, 255, 255))
    im.rect(3, 3, 122, 39, (30, 92, 168, 255))
    text(im, "GANGNAM-GU", 20, 12, (255, 255, 255, 255), 2)
    for x in range(40, 88, 6):
        im.rect(x, 30, 4, 2, (255, 255, 255, 255))
    for (x, y) in ((0, 0), (127, 0), (0, 44), (127, 44)):
        im.put(x, y, T)
    return im


def load_city(name):
    return Img.load(CITY / f"{name}.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fac = facades()
    for n, im in fac.items():
        im.save(OUT / f"{n}.png")
    row = Img(480, 48)
    for i, n in enumerate(FACADE_ORDER):
        row.blit(fac[n], i * 160, 0)
    row.save(OUT / "facade_row_480x48.png")

    sheet, ground = build_ground()
    sheet.save(OUT / "ground_tiles.png")
    strip = foot_strip()
    strip.save(OUT / "foot_strip_480x16.png")
    props = {"prop_pole": pole(), "prop_pot": pot(0), "prop_pot_row": pot_row(), "prop_crates": crates(), "prop_stool": stool()}
    for n, k in RAW_PROP.items():
        props[n] = Img.load(OUT / f"raw_{n}_try{k}.png")
    props["prop_stall_green_veg"] = recolor_awning(props["prop_stall_fruit"], "green")
    props["prop_stall_blue_fruit"] = recolor_awning(props["prop_stall_fruit"], "blue")
    for n, im in props.items():
        if not n.startswith("prop_stall_fruit") and n not in RAW_PROP:
            im.save(OUT / f"{n}.png")

    # 배치(왼쪽 위 좌표, depth = 그림 아래 y). 충돌은 밑동 줄만(station_cross 규칙). 이름판 슬롯(112,64,176,80)·스폰 y288 줄은 비움.
    sky = Img.load(STREET / "skyline_2_480x32.png")
    objs = []

    def add(kind, img, x, y, note=""):
        objs.append({"name": kind, "x": x, "y": y, "w": img.w, "h": img.h, "depth_y": y + img.h, "note": note})
        return img

    scene = Img(480, 320, (0, 0, 0, 255))
    scene.blit(ground, 0, 0)
    scene.rect(0, 0, 480, 64, (0, 0, 0, 255))
    sky_layer = Img(480, 64)
    sky_layer.p[0:32] = [r[:] for r in sky.p]
    scene.blit(sky_layer, 0, 0)
    scene.blit(row, 0, 16)
    scene.blit(strip, 0, 64)

    draw_list = []  # (depth_y, img, x, y)

    def place(kind, img, x, y, note=""):
        add(kind, img, x, y, note)
        draw_list.append((y + img.h, len(draw_list), img, x, y))

    lamp = load_city("streetlight")
    bench = load_city("bench_long")
    vend = load_city("vending")
    post = load_city("postbox")
    trash = load_city("trash_bin")
    rack = load_city("bike_rack")
    tree = load_city("street_tree")
    # 위쪽 시장길(y 80~192)
    place("streetlight", lamp, 32, 64, "가로등(밤 불빛 자리)")
    place("streetlight", lamp, 432, 64, "가로등(밤 불빛 자리)")
    place("utility_pole", props["prop_pole"], 304, 80, "전봇대(전선 포함, 밑동 1칸)")
    place("utility_pole", props["prop_pole"], 80, 96, "전봇대")
    place("stall", props["prop_stall_fruit"], 16, 128, "좌판 과일(PixelLab)")
    place("crates", props["prop_crates"], 64, 144, "상자")
    place("stall", props["prop_stall_green_veg"], 336, 128, "좌판 채소(차양 재채색)")
    place("cart", props["prop_cart_snack"], 392, 128, "분식 포장마차(PixelLab)")
    place("stool", props["prop_stool"], 380, 156)
    place("pot_row", props["prop_pot_row"], 112, 144, "화분 줄(이름판 아래)")
    place("bench", bench, 224, 144, "벤치")
    place("pot", props["prop_pot"], 288, 144, "화분")
    place("vending", vend, 448, 144, "자판기")
    place("postbox", post, 448, 176, "우체통")
    # 아래쪽 골목(y 208~320, 스폰 줄 y288은 비움)
    place("stall", props["prop_stall_blue_fruit"], 16, 208, "좌판(차양 재채색)")
    place("pot_row", props["prop_pot_row"], 72, 224)
    place("utility_pole", props["prop_pole"], 448, 224, "전봇대")
    place("street_tree", tree, 112, 240, "가로수")
    place("bike_rack", rack, 160, 256, "자전거 거치대")
    place("trash_bin", trash, 416, 176, "쓰레기통")
    place("bench", bench, 320, 224, "벤치")
    place("streetlight", lamp, 32, 256, "가로등")
    place("streetlight", lamp, 432, 272, "가로등")
    place("pot_row", props["prop_pot_row"], 336, 272)
    place("crates", props["prop_crates"], 384, 288)
    for _, _, img, x, y in sorted(draw_list, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    sign = name_sign()
    scene.blit(sign, 200 - 64, 144 - 55)
    scene.blit(billboard(), 362, 2)
    objs.append({"name": "place_sign", "x": 112, "y": 64, "w": 176, "h": 80, "note": "이름판 슬롯(판은 슬롯 아래 가운데)"})
    objs.append({"name": "billboard", "x": 362, "y": 2, "w": 116, "h": 36, "note": "전광판(기온)"})
    scene.save(OUT / "_mock_alley_market_1x.png")
    scene.scaled(3).save(OUT / "_mock_alley_market.png")
    (OUT / "layout.json").write_text(json.dumps({"map": [30, 20], "tile": 16, "objects": objs}, ensure_ascii=False, indent=1))

    # 확인 시트: 외벽 3장 + 이어붙인 줄
    sh = Img(480 + 20, 48 * 2 + 3 * 8 + 48 + 8, (214, 208, 196, 255))
    for i, n in enumerate(FACADE_ORDER):
        sh.blit(fac[n], 10 + i * 160, 8)
    sh.blit(row, 10, 8 + 48 + 8)
    sh.scaled(3).save(OUT / "_sheet_facades.png")
    names = ["prop_pole", "prop_stall_fruit", "prop_stall_green_veg", "prop_stall_blue_fruit", "prop_cart_snack", "prop_pot_row", "prop_pot", "prop_crates", "prop_stool"]
    sh2 = Img(10 + sum(props[n].w + 8 for n in names) + 10, 80 + 16 + 16, (214, 208, 196, 255))
    x = 10
    for n in names:
        sh2.blit(props[n], x, 8); x += props[n].w + 8
    for i in range(7):
        sh2.blit(Img.load(OUT / "ground_tiles.png").crop(i * 16, 0, 16, 16), 10 + i * 24, 80)
    sh2.scaled(4).save(OUT / "_sheet_props.png")


if __name__ == "__main__":
    main()

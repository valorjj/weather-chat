#!/usr/bin/env python3
"""R12: alley_market(주택가 골목·시장) 템플릿 정식 조립 (ADR-109, docs/10-regions.md §10~11). 표준 라이브러리만, 결정적(재실행 바이트 동일).

R11 후보(tools/third_party/alley_market_candidates/)의 PixelLab 원본(외벽 3·좌판·분식 포장마차)과 코드 도트(전봇대·화분 …)를 가져와
다듬은 뒤 게임 에셋 규칙(docs/06-assets-2d.md)대로 client/public/assets/ 에 쓴다. PixelLab 호출 없음(크레딧 0).

다듬기(ADR-109 세부):
  - 간판: 영어('hardware'·'laundromat')와 뭉개진 글씨를 판째 덮고 한글 일반 명사(과일·분식·채소·철물·세탁)를 갈무리(Galmuri11) 11x11 비트맵으로 덧그린다
    (글자 비트맵은 GLYPHS: 갈무리 OFL 글꼴을 한 번 갈무리해 둔 11x11 도트).
  - 골목 담장: 좌·우·아래 가장자리 칸(0·29열, 19행, 이미 통과 불가)에 담장 그림(alley_walls)을 덮어 열린 광장 느낌을 줄인다.
  - 바닥: 위 시장길을 모래빛 돌포장으로(주택 벽돌 붉은색과 구분), 아래 골목은 연회색 시멘트 블록 그대로.

출력:
  tiles/alley_tiles.png                       바닥 타일 7개(가로 112x16): 0~2 모래 돌포장, 3~5 시멘트 블록, 6 배수로. gid = index + 1
  decor/alley_row_v{0..2}.png                 480x64 하늘 + 외벽 줄(변형별 순서·간판)
  decor/alley_{foot_strip,walls,pole,stall_red,stall_green,stall_blue,cart,crates,pot,pot_row,stool}.png
  maps/alley_market_v{0..2}.json              30x20 Tiled 맵 (station_cross 와 같은 연출 슬롯: 전광판·이름판·스폰·거치대; 차도·버스 차선·횡단보도·택시 베이는 없음)
실행: python3 tools/build_alley_market.py [--preview]   (--preview: 확인용 목업 3배 확대본을 tools/third_party/alley_market_candidates/_final_v{n}.png 에도 쓴다)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_alley_market_candidates as C  # noqa: E402
from build_alley_market_candidates import OUTLINE, Img, hsh  # noqa: E402
from map_variants import ALLEY_MARKET_VARIANTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "client" / "public" / "assets"
CAND = C.OUT
W, H = 30, 20
COLLISION_GID = 3  # collision 레이어는 gid != 0 이면 통과 불가(station_cross 맵과 같은 값)

# ---------------------------------------------------------------- 갈무리 글자 11x11(글꼴을 12px 격자로 갈무리. T49: 예전 10x10 은 위 1행·오른쪽 1열이 잘려 'ㅊ' 꼭지·'ㅌ' 가운데 획이 빠졌다). 갈무리 OFL(client/public/assets/fonts/OFL.txt)
GLYPHS = {
    "과": ["11111100010", "00000100010", "00000100010", "00000100010", "00100100010", "00100100011", "00100000010", "00100000010", "11111111010", "00000000010", "00000000010"],
    "일": ["00111000010", "01000100010", "10000010010", "10000010010", "01000100010", "00111000010", "01111111110", "00000000010", "01111111110", "01000000000", "01111111110"],
    "분": ["01000000010", "01111111110", "01000000010", "01111111110", "00000000000", "11111111111", "00000100000", "01000100000", "01000000000", "01000000000", "01111111110"],
    "식": ["00010000010", "00010000010", "00010000010", "00101000010", "01000100010", "10000010010", "00000000000", "01111111110", "00000000010", "00000000010", "00000000010"],
    "철": ["00111000010", "00000000010", "11111110010", "00010001110", "00101000010", "11000110010", "01111111110", "00000000010", "01111111110", "01000000000", "01111111110"],
    "물": ["01111111110", "01000000010", "01111111110", "00000000000", "11111111111", "00000100000", "01111111110", "00000000010", "01111111110", "01000000000", "01111111110"],
    "세": ["00010001010", "00010001010", "00010001010", "00010001010", "00010111010", "00101001010", "00101001010", "01000101010", "01000101010", "10000011010", "00000001010"],
    "탁": ["11111100010", "10000000010", "11111100011", "10000000010", "10000000010", "11111100010", "00000000000", "01111111110", "00000000010", "00000000010", "00000000010"],
    "채": ["00111001010", "00000001010", "11111111010", "00010001010", "00010001010", "00010001110", "00101001010", "00101001010", "01000101010", "10000011010", "00000001010"],
    "소": ["00000100000", "00000100000", "00000100000", "00001010000", "00010001000", "00100000100", "01000100010", "00000100000", "00000100000", "11111111111", "00000000000"],
}
SIGN_TEXT = {"fruit": "과일", "snack": "분식", "veg": "채소", "hardware": "철물", "laundry": "세탁"}
GLYPH_ADV = 12  # 글자 폭 11 + 사이 1


def text_width(s):
    return GLYPH_ADV * len(s) - 1


def draw_text(im, s, x, y, color):
    for ch in s:
        for gy, row in enumerate(GLYPHS[ch]):
            for gx, v in enumerate(row):
                if v == "1":
                    im.put(x + gx, y + gy, color)
        x += GLYPH_ADV


def plate(im, x0, y0, w, h, fill, edge, text, color):
    """간판 판(바깥 선 1px + 안쪽 면) + 글자 가운데 정렬. 글자 11px 높이라 안쪽 높이는 11 이상."""
    im.rect(x0, y0, w, h, edge)
    im.rect(x0 + 1, y0 + 1, w - 2, h - 2, fill)
    tx = x0 + (w - text_width(text)) // 2
    ty = y0 + 1 + (h - 2 - 11) // 2
    draw_text(im, text, tx, ty, color)


WOOD, WOOD_EDGE, WOOD_TEXT = (236, 208, 160, 255), (88, 56, 44, 255), (76, 44, 32, 255)
BLUE, BLUE_EDGE, WHITE = (30, 112, 176, 255), (22, 40, 70, 255), (250, 250, 244, 255)


# ---------------------------------------------------------------- 외벽
def load_facades():
    fac = C.facades()
    # 철물·세탁: 영어 간판 판(철물 x8..79·세탁 x90..152, y11..20)을 더 높은 파란 판으로 덮고 한글을 넣는다
    plate(fac["facade_hardware"], 8, 7, 72, 14, BLUE, BLUE_EDGE, SIGN_TEXT["hardware"], WHITE)
    plate(fac["facade_hardware"], 90, 7, 63, 14, BLUE, BLUE_EDGE, SIGN_TEXT["laundry"], WHITE)
    return fac


STALL_SLICES = ((0, 53), (53, 53), (106, 54))  # 시장 외벽의 좌판 3칸(x, 폭)
STALL_KIND = ("fruit", "snack", "veg")  # 좌판 칸별 간판(0 과일·1 분식·2 채소)


def market_facade(raw, order):
    """시장 상가 160x48: 좌판 3칸을 order 순서로 다시 놓고 위의 뭉개진 판을 한글 나무 간판으로 덮는다."""
    out = Img(160, 48)
    x = 0
    for k in order:
        sx, sw = STALL_SLICES[k]
        out.blit(raw.crop(sx, 0, sw, 48), x, 0)
        # 슬라이스 안 간판 중심: 좌판 칸 가운데(칸 폭의 절반, 오른쪽 기둥 쪽으로 1px)
        plate(out, x + (sw - 25) // 2 + 1, 3, 25, 14, WOOD, WOOD_EDGE, SIGN_TEXT[STALL_KIND[k]], WOOD_TEXT)
        x += sw
    return out


def row_image(variant_row):
    """하늘 32 + 외벽 줄(480x48, y16부터) = 480x64. 검은 바탕 위에 겹친다."""
    order, stall_order = variant_row
    fac = load_facades()
    parts = {"market": market_facade(fac["facade_market"], stall_order), "hardware": fac["facade_hardware"], "house": fac["facade_house"]}
    sky = Img.load(C.STREET / "skyline_2_480x32.png")
    im = Img(480, 64, (0, 0, 0, 255))
    im.blit(sky, 0, 0)
    for i, name in enumerate(order):
        im.blit(parts[name], i * 160, 16)
    return im


# ---------------------------------------------------------------- 바닥
def sand_paver(v):
    """위 시장길: 모래빛 돌포장(8x8 돌이 반 칸씩 엇갈림). 주택 벽돌(붉은 갈색)과 색을 갈라 놓았다."""
    im = Img(16, 16)
    base = [(206, 186, 142), (198, 178, 134), (212, 194, 152)]
    for y in range(16):
        row = y // 8
        off = (row % 2) * 4
        for x in range(16):
            bx = ((x + off) % 16) // 8
            c = base[hsh(bx, row, v) % 3]
            if y % 8 == 7 or (x + off) % 8 == 7:
                c = (164, 144, 108)
            elif y % 8 == 0 or (x + off) % 8 == 0:
                c = (220, 204, 164)
            elif hsh(x, y, v + 5) % 19 == 0:
                c = (186, 166, 124)
            im.put(x, y, c + (255,))
    return im


def ground_tiles():
    tiles = [sand_paver(0), sand_paver(1), sand_paver(2), C.slab(0), C.slab(1), C.slab(2), C.gutter()]
    sheet = Img(16 * len(tiles), 16)
    for i, t in enumerate(tiles):
        sheet.blit(t, i * 16, 0)
    return sheet


def ground_gids():
    """위(행 0~11) 돌포장 gid 1~3, 12행 배수로 gid 7, 아래(13~19) 시멘트 gid 4~6. 모든 변형이 같다."""
    out = []
    for r in range(H):
        for c in range(W):
            if r <= 11:
                out.append(1 + hsh(c, r) % 3)
            elif r == 12:
                out.append(7)
            else:
                out.append(4 + hsh(c, r) % 3)
    return out


# ---------------------------------------------------------------- 담장(좌·우·아래)
def walls():
    """480x256(맵 4~19행). 왼쪽 0열·오른쪽 29열·아래 19행에 콘크리트 블록 담장 윗면 + 안쪽 그림자 + 담쟁이."""
    im = Img(480, 256)
    cap, cap_hi, joint, shade = (176, 170, 158, 255), (206, 200, 188, 255), (124, 118, 110, 255), (96, 88, 82, 255)
    ivy = [(70, 128, 72, 255), (92, 158, 84, 255)]

    def block(x0, y0, w, h, vertical):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                c = cap
                if hsh(x, y, 3) % 13 == 0:
                    c = (166, 160, 148, 255)
                im.put(x, y, c)
        if vertical:
            for y in range(y0, y0 + h, 16):
                im.rect(x0, y, w, 1, joint)
        else:
            for x in range(x0, x0 + w, 16):
                im.rect(x, y0, 1, h, joint)

    block(0, 0, 16, 256, True)  # 왼쪽
    block(464, 0, 16, 256, True)  # 오른쪽
    block(16, 240, 448, 16, False)  # 아래
    # 윗면 하이라이트(바깥 쪽 가장자리)와 안쪽 그림자
    im.rect(0, 0, 3, 256, cap_hi)
    im.rect(477, 0, 3, 256, cap_hi)
    im.rect(13, 0, 3, 240, shade)
    im.rect(464, 0, 3, 240, shade)
    im.rect(16, 240, 448, 3, cap_hi)
    im.rect(0, 253, 480, 3, cap_hi)
    im.rect(16, 237, 448, 3, shade)
    # 담쟁이 덩굴 몇 군데(결정적 위치)
    for k in range(7):
        y = 14 + k * 33 + hsh(k, 1) % 9
        for side in (0, 1):
            x = 2 + (hsh(k, 7 + side) % 5) if side == 0 else 470 + (hsh(k, 9) % 5)
            im.rect(x, y, 6, 5, ivy[0])
            im.rect(x + 1, y, 3, 2, ivy[1])
    for k in range(10):
        x = 40 + k * 41 + hsh(k, 4) % 13
        im.rect(x, 241, 7, 5, ivy[0])
        im.rect(x + 2, 241, 3, 2, ivy[1])
    # 쓰레기통·수도 계량기 상자 같은 담장 설비
    im.rect(4, 120, 8, 10, OUTLINE)
    im.rect(5, 121, 6, 8, (96, 106, 112, 255))
    im.rect(468, 200, 8, 10, OUTLINE)
    im.rect(469, 201, 6, 8, (96, 106, 112, 255))
    return im


# ---------------------------------------------------------------- 소품 그림
def prop_images():
    p = {}
    stall = Img.load(CAND / "raw_prop_stall_fruit_try1.png")
    p["alley_pole"] = C.pole()
    p["alley_stall_red"] = stall
    p["alley_stall_green"] = C.recolor_awning(stall, "green")
    p["alley_stall_blue"] = C.recolor_awning(stall, "blue")
    p["alley_cart"] = Img.load(CAND / "raw_prop_cart_snack_try1.png")
    p["alley_crates"] = C.crates()
    p["alley_pot"] = C.pot(0)
    p["alley_pot_row"] = C.pot_row()
    p["alley_stool"] = C.stool()
    p["alley_foot_strip"] = C.foot_strip()
    p["alley_walls"] = walls()
    return p


# ---------------------------------------------------------------- 배치 (이름, 왼쪽 위 칸 x, y, 가로 칸, 세로 칸, 막을 밑동 행 수)
LAMPS = [("streetlight", 2, 4, 1, 2, 1), ("streetlight", 27, 4, 1, 2, 1)]
FIXED_MID = [("alley_pot_row", 7, 9, 2, 1, 1), ("bench", 14, 9, 4, 1, 1), ("alley_pot", 18, 9, 1, 1, 1), ("alley_pole", 19, 5, 1, 4, 1)]
RIGHT_STREET = [("vending", 28, 9, 1, 2, 1), ("postbox", 28, 11, 1, 1, 1)]
LOWER_FIXED = [("alley_pole", 28, 14, 1, 4, 1), ("bench", 20, 14, 4, 1, 1), ("streetlight", 2, 16, 1, 2, 1), ("streetlight", 27, 17, 1, 2, 1), ("alley_pot_row", 21, 17, 2, 1, 1)]
LAYOUTS = {
    # 지금 목업 배치(과일 좌판 왼쪽 · 채소 좌판·분식 포장마차 오른쪽 · 아래 파란 차양 좌판)
    "base": LAMPS + FIXED_MID + RIGHT_STREET + LOWER_FIXED + [
        ("alley_pole", 5, 6, 1, 4, 1), ("alley_stall_red", 1, 8, 3, 2, 1), ("alley_crates", 4, 9, 1, 1, 1),
        ("alley_stall_green", 21, 8, 3, 2, 1), ("alley_cart", 24, 8, 3, 2, 1), ("alley_stool", 26, 10, 1, 1, 1), ("trash_bin", 26, 11, 1, 1, 1),
        ("alley_stall_blue", 1, 13, 3, 2, 1), ("alley_pot_row", 5, 14, 2, 1, 1), ("street_tree", 7, 15, 2, 2, 1), ("bike_rack", 10, 16, 2, 1, 1),
        ("alley_crates", 25, 16, 1, 1, 1),
    ],
    # 좌판·포장마차가 양쪽 줄에 모두 있는 시장 쪽
    "stalls": LAMPS + FIXED_MID + RIGHT_STREET + LOWER_FIXED + [
        ("alley_pole", 5, 6, 1, 4, 1), ("alley_stall_green", 1, 8, 3, 2, 1), ("alley_crates", 4, 9, 1, 1, 1),
        ("alley_cart", 21, 8, 3, 2, 1), ("alley_stall_red", 24, 8, 3, 2, 1), ("alley_stool", 20, 10, 1, 1, 1), ("trash_bin", 25, 11, 1, 1, 1),
        ("alley_cart", 1, 13, 3, 2, 1), ("alley_stall_blue", 24, 13, 3, 2, 1), ("alley_pot_row", 5, 14, 2, 1, 1), ("bike_rack", 10, 16, 2, 1, 1),
        ("alley_stool", 4, 15, 1, 1, 1), ("alley_crates", 14, 16, 1, 1, 1),
    ],
    # 화분·가로수가 많은 조용한 골목
    "quiet": LAMPS + FIXED_MID + RIGHT_STREET + LOWER_FIXED + [
        ("alley_pole", 5, 6, 1, 4, 1), ("alley_stall_blue", 1, 8, 3, 2, 1), ("alley_crates", 4, 9, 1, 1, 1),
        ("street_tree", 21, 8, 2, 2, 1), ("alley_pot", 23, 9, 1, 1, 1), ("alley_cart", 24, 8, 3, 2, 1), ("alley_stool", 26, 10, 1, 1, 1), ("trash_bin", 26, 11, 1, 1, 1),
        ("street_tree", 1, 14, 2, 2, 1), ("alley_pot_row", 4, 15, 2, 1, 1), ("street_tree", 13, 14, 2, 2, 1), ("bike_rack", 8, 17, 2, 1, 1),
        ("alley_pot", 25, 16, 1, 1, 1),
    ],
}
SPAWN_TILES = [(x, 18) for x in (5, 8, 11, 14, 15, 20, 23, 26)]
BOARD_TILE = (14, 5)
STAND_TILES = [(4, 5), (7, 5), (10, 5), (18, 5), (21, 5), (24, 5)]
PROP_STANDS = ["UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE"]
BILLBOARD_RECT = (362, 2, 116, 36)
PLACE_SIGN_RECT = (152, 0, 176, 66)  # 위쪽 외벽 앞 가운데(ADR-119). station_cross(tools/gen_placeholder_assets.py)와 같아야 한다
SIGN_SLOT_TILES = (9, 0, 21, 5)  # 이름판 슬롯 칸 범위 [x0, y0, x1, y1) (x 9.5~20.5열 → 바깥 칸으로 올림)


def decor_images_for(variant):
    layout = next(v[3] for v in ALLEY_MARKET_VARIANTS if v[0] == variant)
    return [("alley_row_v%d" % variant, 0, 0, 30, 4, 4), ("alley_foot_strip", 0, 4, 30, 1, 0), ("alley_walls", 0, 4, 30, 16, 0)] + LAYOUTS[layout]


def check_layout(variant, items=None):
    """겹침·이름판 슬롯·스폰 줄을 검사한다(어기면 AssertionError). items: 표에 없는 변형(을지로, build_euljiro.py)의 배치 목록"""
    taken = {}
    for name, tx, ty, tw, th, base in (items or decor_images_for(variant))[3:]:
        for yy in range(ty + th - base, ty + th):
            for xx in range(tx, tx + tw):
                assert (xx, yy) not in taken, f"v{variant}: {name}({tx},{ty}) 밑동이 {taken[(xx, yy)]} 와 겹침"
                taken[(xx, yy)] = name
        x0, y0, x1, y1 = SIGN_SLOT_TILES
        assert tx + tw <= x0 or tx >= x1 or ty + th <= y0 or ty >= y1, f"v{variant}: {name} 가 이름판 슬롯과 겹침"
        assert 0 < tx and tx + tw < W and ty >= 4 and ty + th < H, f"v{variant}: {name} 가 담장·외벽 줄과 겹침"
    for s in SPAWN_TILES:
        assert s not in taken, f"v{variant}: 스폰 {s} 가 {taken[s]} 에 막힘"


# ---------------------------------------------------------------- 맵 JSON
def build_map(variant, items=None):
    ground = ground_gids()
    collision = []
    for y in range(H):
        for x in range(W):
            collision.append(COLLISION_GID if (x in (0, W - 1) or y == H - 1 or y < 4) else 0)
    decor_images = items or decor_images_for(variant)
    for _n, tx, ty, tw, th, base in decor_images:
        for yy in range(ty + th - base, ty + th):
            for xx in range(tx, tx + tw):
                collision[yy * W + xx] = COLLISION_GID

    objects, nid = [], 1

    def add(name, typ, x, y, w=16, h=16):
        nonlocal nid
        objects.append({"id": nid, "name": name, "type": typ, "x": x, "y": y, "width": w, "height": h, "rotation": 0, "visible": True})
        nid += 1

    for i, (tx, ty) in enumerate(SPAWN_TILES):
        add(f"spawn_{i + 1}", "spawn", tx * 16, ty * 16)
    add("board", "board", BOARD_TILE[0] * 16, BOARD_TILE[1] * 16)
    for name, (tx, ty) in zip(PROP_STANDS, STAND_TILES):
        add(name, "prop_stand", tx * 16, ty * 16)
    for name, tx, ty, tw, th, _b in decor_images:
        add(name, "decor_image", tx * 16, ty * 16, tw * 16, th * 16)
    add("billboard", "billboard", *BILLBOARD_RECT)
    add("place_sign", "place_sign", *PLACE_SIGN_RECT)  # 차도·bus_lane·crosswalk·taxi_bay 오브젝트는 없다(ADR-088: 버스·택시·신호등이 나오지 않는다)
    return {
        "compressionlevel": -1, "height": H, "infinite": False,
        "layers": [
            {"id": 1, "name": "ground", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": ground},
            {"id": 2, "name": "collision", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": False, "data": collision},
            {"id": 3, "name": "objects", "type": "objectgroup", "draworder": "topdown", "x": 0, "y": 0, "opacity": 1, "visible": True, "objects": objects},
            {"id": 4, "name": "decor", "type": "tilelayer", "width": W, "height": H, "x": 0, "y": 0, "opacity": 1, "visible": True, "data": [0] * (W * H)},
        ],
        "nextlayerid": 5, "nextobjectid": nid, "orientation": "orthogonal", "renderorder": "right-down", "tiledversion": "1.10.2",
        "tileheight": 16,
        "tilesets": [{"columns": 7, "firstgid": 1, "image": "../tiles/alley_tiles.png", "imageheight": 16, "imagewidth": 112, "margin": 0,
                      "name": "alley_tiles", "spacing": 0, "tilecount": 7, "tileheight": 16, "tilewidth": 16}],
        "tilewidth": 16, "type": "map", "version": "1.10", "width": W,
    }


# ---------------------------------------------------------------- 확인용 목업(게임 렌더 순서: 바닥 → 담장·발밑 띠(depth 2) → 그림 아래 y 순)
def mock(variant, props, rows, sheet):
    scene = Img(480, 320, (0, 0, 0, 255))
    gids = ground_gids()
    for i, g in enumerate(gids):
        scene.blit(sheet.crop((g - 1) * 16, 0, 16, 16), (i % W) * 16, (i // W) * 16)
    draw = []
    for name, tx, ty, tw, th, _b in decor_images_for(variant):
        if name.startswith("alley_row"):
            img, depth = rows[variant], 64
        else:
            img = props.get(name) or Img.load(C.CITY / f"{'bench_long' if name == 'bench' else name}.png")
            depth = 2 if name in ("alley_foot_strip", "alley_walls") else ty * 16 + img.h
        draw.append((depth, len(draw), img, tx * 16, ty * 16))
    for _d, _i, img, x, y in sorted(draw, key=lambda t: (t[0], t[1])):
        scene.blit(img, x, y)
    scene.blit(C.name_sign(), 200 - 64, 144 - 55)
    scene.blit(C.billboard(), 362, 2)
    return scene


def main():
    preview = "--preview" in sys.argv
    (ASSETS / "decor").mkdir(parents=True, exist_ok=True)
    (ASSETS / "maps").mkdir(parents=True, exist_ok=True)
    sheet = ground_tiles()
    sheet.save(ASSETS / "tiles" / "alley_tiles.png")
    props = prop_images()
    for name, im in props.items():
        im.save(ASSETS / "decor" / f"{name}.png")
    rows = {}
    for variant, order, stall_order, _layout in ALLEY_MARKET_VARIANTS:
        check_layout(variant)
        rows[variant] = row_image((order, stall_order))
        rows[variant].save(ASSETS / "decor" / f"alley_row_v{variant}.png")
        (ASSETS / "maps" / f"alley_market_v{variant}.json").write_text(json.dumps(build_map(variant), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if preview:
            mock(variant, props, rows, sheet).scaled(3).save(CAND / f"_final_v{variant}.png")
    print(f"alley_market assets written to {ASSETS}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""R16: 역 장소 전용 꾸밈(ADR-118) 후보 조립 — 기존 station_cross(강남 사거리, 변형 0) 맵 위에 '역 출구 + 역 소품 + 역 이름판'을 덮개로 얹은
30x20 목업(3배 확대 1440x960)과 확인 시트를 만든다. 코드로 그릴 수 있는 것은 코드로 그리고, PixelLab은 출구 캐노피·판매기 같은 대안 후보에만 쓴다.
표준 라이브러리만, 결정적 출력. 게임 에셋·맵 JSON·클라이언트·서버는 읽기만 하고 쓰지 않는다.

실행: python3 tools/build_station_candidates.py
입력: client/public/assets/{maps/gangnam_plaza.json, tiles/plaza_tiles.png, decor/*.png} (읽기 전용: 바탕 = 강남 사거리 변형 0),
      tools/third_party/station_candidates/_ref_sign_yeoksam.png (역삼 이름판 참고 그림: 클라이언트 placeSign.ts 레이아웃 + 갈무리 11px 캔버스를 한 번 그려 저장),
      tools/third_party/station_candidates/raw_*_try*.png (PixelLab 원본, build_station_pixellab.py가 만듦, 있을 때만)
출력: tools/third_party/station_candidates/ 안의 st_*.png(코드 그림), alt_*.png(PixelLab 대안), _mock_station.png(3배)·_mock_station_1x.png,
      _sheet_station.png, layout.json
역 출구 번호는 그림에 넣지 않고(숫자 없는 몸통 `st_exit.png`) 장소별로 코드가 숫자판을 덧그린다(`exit_number_plate`).
노선 색은 클라이언트 LINE_STYLES 값을 색 값으로만 쓴다(실제 운영사 로고·노선도 이미지 없음).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_alley_market_candidates import Img, OUTLINE, T, hsh, text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "station_candidates"
ASSETS = ROOT / "client" / "public" / "assets"

# 클라이언트 placeSign.ts LINE_STYLES 와 같은 색 값(여기서는 2호선 = 역삼). 공식 표기 대조는 R7 때 별도 과제.
LINE_COLOR = {"2": (0, 168, 77), "3": (239, 124, 28), "9": (189, 176, 146)}

STEEL = (116, 124, 138, 255)
STEEL_D = (74, 80, 94, 255)
STEEL_L = (170, 178, 190, 255)
GLASS = (156, 208, 232, 255)
GLASS_L = (206, 238, 248, 255)
GLASS_D = (104, 160, 196, 255)
DARK = (26, 28, 40, 255)
YELLOW = (234, 198, 54, 255)
YELLOW_D = (186, 150, 30, 255)
WHITE = (246, 248, 250, 255)


def c4(c, a=255):
    return tuple(c[:3]) + (a,)


# ---------------------------------------------------------------- 숫자(5x7)와 출구 번호판
DIGIT5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
}


def exit_number_plate(num):
    """출구 번호판(숫자만, 1~2자리): 짙은 청색 면 + 흰 테두리·흰 숫자 5x7. 한 자리 15x13, 두 자리 21x13."""
    n = len(num)
    w = 5 * n + (n - 1) + 6 + 4
    im = Img(w, 13)
    im.rect(0, 0, w, 13, OUTLINE)
    im.rect(1, 1, w - 2, 11, WHITE)
    im.rect(2, 2, w - 4, 9, (22, 62, 128, 255))
    x = 5
    for ch in num:
        for yy, row in enumerate(DIGIT5X7[ch]):
            for xx, v in enumerate(row):
                if v == "1":
                    im.put(x + xx, 3 + yy - 0, WHITE)
        x += 6
    # 모서리 한 칸 깎기
    for (px, py) in ((0, 0), (w - 1, 0), (0, 12), (w - 1, 12)):
        im.put(px, py, T)
    return im


def paint_alt_exit_sign(im, num):
    """PixelLab 출구(B안)의 윗면 빈 흰 표지판(약 24x5)을 짙은 청색으로 칠하고 3x5 숫자를 흰색으로 얹는다(제자리 수정)."""
    ys = [y for y in range(0, 10) for x in range(12, 38) if min(im.p[y][x][:3]) > 200 and im.p[y][x][3] == 255]
    y0, y1 = min(ys), max(ys)
    for y in range(y0, y1 + 1):
        for x in range(13, 37):
            if min(im.p[y][x][:3]) > 200 and im.p[y][x][3] == 255:
                im.p[y][x] = (22, 62, 128, 255)
    text(im, num, 24 - (4 * len(num) - 1) // 2, y0 + (y1 - y0 + 1 - 5) // 2, WHITE)


# ---------------------------------------------------------------- 역 출구 몸통(48x48, 숫자 없음)
def station_exit():
    """지하 계단 입구: 유리 지붕(캐노피) + 유리 옆벽 + 어두운 계단통 + 안전 노란 점자블록 앞마당. 윗부분 8행은 비워 두고 번호판(15x13)을 (ox+17, oy)에 얹는다."""
    im = Img(48, 48)
    # 앞마당(점자블록)과 받침: y 40~47
    im.rect(2, 40, 44, 8, OUTLINE)
    im.rect(3, 41, 42, 6, STEEL_D)
    im.rect(4, 42, 40, 4, YELLOW)
    for x in range(5, 43, 3):
        for y in (43, 45):
            im.put(x, y, YELLOW_D)
    im.rect(3, 47, 42, 1, (50, 52, 62, 255))
    # 계단통(어두운 입구) y 24~40, x 9~38
    im.rect(8, 22, 32, 19, OUTLINE)
    im.rect(9, 23, 30, 17, DARK)
    # 내려가는 계단: 위로 갈수록 좁고 어둡다
    steps = [(36, (92, 100, 120)), (33, (74, 82, 102)), (30, (58, 64, 84)), (27, (44, 50, 68)), (25, (34, 38, 54))]
    for y, col in steps:
        inset = (36 - y) // 3
        im.rect(10 + inset, y, 28 - 2 * inset, 2, c4(col))
        im.rect(10 + inset, y + 1, 28 - 2 * inset, 1, c4(tuple(max(0, v - 22) for v in col)))
    # 가운데 손잡이 난간(노란 끝) + 양옆 난간
    im.rect(23, 28, 2, 12, STEEL_L)
    im.rect(23, 27, 2, 2, YELLOW)
    for x in (12, 35):
        im.rect(x, 30, 1, 10, STEEL_L)
    # 옆벽: 유리 + 철 기둥
    for x0 in (2, 40):
        im.rect(x0, 22, 6, 19, OUTLINE)
        im.rect(x0 + 1, 23, 4, 17, GLASS)
        im.rect(x0 + 1, 23, 1, 17, GLASS_L)
        im.rect(x0 + 1, 31, 4, 1, STEEL)
    for x in (7, 39):  # 철 기둥(안쪽)
        im.rect(x, 22, 2, 19, STEEL_D)
        im.rect(x, 22, 1, 19, STEEL)
    # 지붕: 앞면(두께) + 윗면 유리
    im.rect(0, 12, 48, 11, OUTLINE)
    im.rect(1, 13, 46, 8, GLASS)
    for x in range(5, 46, 11):  # 유리 사이 철 프레임
        im.rect(x, 13, 1, 8, STEEL_D)
    for x in range(2, 46, 11):  # 유리 반사 사선
        im.put(x, 15, GLASS_L); im.put(x + 1, 14, GLASS_L); im.put(x + 2, 13, GLASS_L)
        im.put(x + 1, 16, GLASS_L); im.put(x + 2, 15, GLASS_L)
    im.rect(1, 21, 46, 2, STEEL_D)  # 지붕 앞 두께(철 테두리)
    im.rect(1, 21, 46, 1, STEEL)
    im.rect(1, 13, 46, 1, GLASS_L)
    # 윗면(뒤로 눕는 지붕 면): 기울어져 보이는 얇은 층
    im.rect(4, 9, 40, 4, OUTLINE)
    im.rect(5, 10, 38, 2, GLASS_D)
    for x in range(8, 43, 9):
        im.rect(x, 10, 1, 2, STEEL_D)
    return im


# ---------------------------------------------------------------- 안내 기둥(16x32)
def guide_pillar(line_rgb):
    """역 안내 기둥: 위 머리 상자(노선 색 띠 + 흰 안내면 + 노선 색 동그라미·화살표) + 철 기둥. 노선 색은 칠하는 쪽이 정한다."""
    lc = c4(line_rgb)
    im = Img(16, 32)
    im.rect(4, 29, 8, 3, OUTLINE); im.rect(5, 30, 6, 1, STEEL_D)          # 받침
    im.rect(6, 12, 4, 18, OUTLINE); im.rect(7, 12, 2, 18, STEEL); im.rect(7, 12, 1, 18, STEEL_L)  # 기둥
    im.rect(0, 0, 16, 13, OUTLINE)                                         # 머리 상자
    im.rect(1, 1, 14, 3, lc)                                                # 노선 색 띠
    im.rect(1, 4, 14, 8, WHITE)
    im.rect(3, 5, 6, 6, OUTLINE); im.rect(4, 6, 4, 4, lc)                  # 노선 동그라미
    im.rect(5, 7, 2, 2, WHITE)
    im.rect(10, 7, 3, 1, OUTLINE); im.put(12, 6, OUTLINE); im.put(12, 8, OUTLINE)  # 오른쪽 화살표
    im.rect(1, 11, 14, 1, (200, 206, 216, 255))
    return im


# ---------------------------------------------------------------- 승차권 판매기·교통카드 충전기(16x32)
def machine(body, accent, kind):
    """kind 'ticket' = 큰 화면 + 숫자 판 + 지폐 투입구 + 승차권 배출구, 'charger' = 작은 화면 + 카드 올리는 판(빛남)."""
    im = Img(16, 32)
    im.rect(1, 1, 14, 30, OUTLINE)
    im.rect(2, 2, 12, 28, body)
    im.rect(2, 2, 1, 28, c4(tuple(min(255, v + 36) for v in body[:3])))
    im.rect(13, 2, 1, 28, c4(tuple(max(0, v - 36) for v in body[:3])))
    im.rect(3, 3, 10, 2, accent)                                            # 윗 띠
    if kind == "ticket":
        im.rect(3, 6, 10, 8, OUTLINE); im.rect(4, 7, 8, 6, (34, 74, 98, 255))   # 화면
        for y in (8, 10, 12):
            im.rect(5, y, 6, 1, (140, 220, 235, 255))
        for r in range(3):                                                  # 숫자 판 3x3
            for cc in range(3):
                im.rect(4 + cc * 3, 16 + r * 3, 2, 2, (210, 214, 222, 255))
        im.rect(4, 26, 8, 2, OUTLINE); im.rect(5, 26, 6, 1, DARK)           # 배출구
    else:
        im.rect(4, 6, 8, 5, OUTLINE); im.rect(5, 7, 6, 3, (34, 74, 98, 255)); im.rect(6, 8, 4, 1, (140, 220, 235, 255))
        im.rect(3, 13, 10, 9, OUTLINE); im.rect(4, 14, 8, 7, (238, 244, 250, 255))   # 카드 올리는 판
        im.rect(5, 16, 6, 4, OUTLINE); im.rect(6, 17, 4, 2, accent)          # 카드 모양
        im.rect(7, 15, 2, 1, (120, 130, 150, 255))
        im.rect(4, 24, 8, 3, OUTLINE); im.rect(5, 25, 6, 1, DARK)
    im.rect(5, 29, 6, 2, STEEL_D)
    return im


# ---------------------------------------------------------------- 공공자전거 거치대(48x16)
def bike(x0, im, body, basket, mint_rim=(70, 190, 156, 255)):
    """앞에서 본 자전거(11x15): 안장·핸들(손잡이)·앞 바구니(격자)·흙받이·앞바퀴(세로로 좁은 바퀴)."""
    im.rect(x0 + 4, 0, 3, 2, OUTLINE); im.rect(x0 + 5, 0, 1, 1, STEEL_L)                    # 안장
    im.rect(x0, 2, 2, 3, OUTLINE); im.rect(x0 + 9, 2, 2, 3, OUTLINE)                        # 손잡이
    im.rect(x0 + 2, 3, 7, 1, OUTLINE); im.rect(x0 + 2, 3, 7, 1, STEEL_L)                    # 핸들 가로대
    im.rect(x0 + 2, 4, 7, 6, OUTLINE); im.rect(x0 + 3, 5, 5, 4, basket)                     # 앞 바구니
    im.rect(x0 + 5, 5, 1, 4, (36, 112, 92, 255)); im.rect(x0 + 3, 7, 5, 1, (36, 112, 92, 255))
    im.rect(x0 + 4, 10, 3, 1, body)                                                         # 흙받이·포크
    im.rect(x0 + 4, 11, 3, 4, OUTLINE); im.rect(x0 + 5, 11, 1, 4, mint_rim)      # 앞바퀴


def bike_dock():
    """공공자전거 거치대(실제 브랜드 아님): 민트색 자전거 3대 + 바닥 레일 + 거치 머리·충전 램프. 기존 `bike_rack`(32x16)을 대신한다."""
    im = Img(48, 16)
    mint = (70, 190, 156, 255)
    for i in range(3):
        bike(2 + i * 15, im, mint, (110, 214, 180, 255))
    im.rect(0, 14, 48, 2, OUTLINE); im.rect(1, 14, 46, 1, STEEL)                            # 레일
    for i in range(3):
        im.put(7 + i * 15, 14, (90, 230, 120, 255))                                         # 충전 램프
    return im


# ---------------------------------------------------------------- 엘리베이터 유리 박스(32x48)
def elevator():
    """지하 연결 엘리베이터: 유리 4면 + 철 프레임 + 안쪽 보이는 문·호출 버튼판 + 위 작은 지붕."""
    im = Img(32, 48)
    im.rect(0, 2, 32, 4, OUTLINE); im.rect(1, 3, 30, 2, STEEL)                             # 지붕
    im.rect(1, 3, 30, 1, STEEL_L)
    im.rect(1, 6, 30, 40, OUTLINE)
    im.rect(2, 7, 28, 38, GLASS)
    for y in range(9, 44, 8):                                                              # 유리 반사
        im.rect(4, y, 6, 1, GLASS_L); im.rect(5, y + 1, 4, 1, GLASS_L)
    im.rect(3, 12, 26, 33, (88, 98, 118, 255))                                             # 안쪽(어두운 벽)
    im.rect(4, 13, 24, 31, (150, 160, 176, 255))
    im.rect(5, 15, 10, 29, (196, 204, 214, 255)); im.rect(15, 15, 1, 29, OUTLINE); im.rect(16, 15, 10, 29, (186, 194, 206, 255))  # 문 두 짝
    im.rect(15, 15, 2, 29, STEEL_D)
    im.rect(27, 24, 3, 6, OUTLINE); im.rect(28, 25, 1, 1, (90, 220, 120, 255)); im.rect(28, 27, 1, 1, (240, 90, 80, 255))   # 호출 버튼
    for x in (1, 29):                                                                       # 철 기둥
        im.rect(x, 6, 2, 41, STEEL_D); im.rect(x, 6, 1, 41, STEEL)
    im.rect(0, 46, 32, 2, OUTLINE); im.rect(1, 46, 30, 1, STEEL)                            # 바닥 받침
    im.rect(8, 8, 16, 3, OUTLINE); im.rect(9, 9, 14, 1, (40, 70, 100, 255))                  # 윗 표시창(층)
    im.put(15, 9, (140, 220, 235, 255)); im.put(16, 9, (140, 220, 235, 255))
    return im


# ---------------------------------------------------------------- 지하철 환기구(32x16)
def vent():
    """낮은 환기구 상자: 철판 + 가로 살(루버) + 노란 줄무늬 가장자리. 위로 열기가 오르는 줄 두 개."""
    im = Img(32, 16)
    im.rect(0, 3, 32, 13, OUTLINE)
    im.rect(1, 4, 30, 11, (112, 118, 130, 255))
    im.rect(1, 4, 30, 2, STEEL_L)                                                           # 윗면 빛
    for y in (7, 9, 11, 13):
        im.rect(3, y, 26, 1, DARK); im.rect(3, y + 1, 26, 1, (150, 156, 168, 255))
    for x in range(1, 31, 4):                                                               # 줄무늬 가장자리 아래
        im.rect(x, 14, 2, 1, YELLOW)
    im.rect(1, 14, 30, 1, (86, 92, 104, 255))
    for x in range(1, 31, 4):
        im.rect(x, 14, 2, 1, YELLOW)
    return im


# ---------------------------------------------------------------- 바탕(강남 변형 0) 그리기
def base_scene():
    m = json.load(open(ASSETS / "maps" / "gangnam_plaza.json"))
    ts = Img.load(ASSETS / "tiles" / "plaza_tiles.png")
    sc = Img(480, 320, (0, 0, 0, 255))
    ground = [l for l in m["layers"] if l["name"] == "ground"][0]["data"]
    for i, v in enumerate(ground):
        if v:
            sc.blit(ts.crop((v - 1) * 16, 0, 16, 16), (i % 30) * 16, (i // 30) * 16)
    objs = [o for l in m["layers"] if l["type"] == "objectgroup" for o in l["objects"] if o["type"] == "decor_image"]
    return sc, objs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    green = LINE_COLOR["2"]
    sprites = {
        "st_exit": station_exit(),
        "st_guide_pillar": guide_pillar(green),
        "st_ticket_machine": machine((52, 96, 170, 255), (240, 190, 40, 255), "ticket"),
        "st_card_charger": machine((46, 150, 140, 255), (240, 240, 244, 255), "charger"),
        "st_bike_dock": bike_dock(),
        "st_elevator": elevator(),
        "st_vent": vent(),
    }
    plates = {n: exit_number_plate(n) for n in ("3", "4")}
    for n, im in sprites.items():
        im.save(OUT / f"{n}.png")
    for n, im in plates.items():
        im.save(OUT / f"st_exit_no_{n}.png")

    # PixelLab 대안(있을 때만; 실제로 쓰는 시도 번호는 여기서 고른다)
    ALT = {"alt_exit": ("exit_canopy", 1), "alt_ticket_machine": ("ticket_machine", 1)}
    alts = {}
    for out_name, (src, k) in ALT.items():
        p = OUT / f"raw_{src}_try{k}.png"
        if p.exists():
            alts[out_name] = Img.load(p)
            alts[out_name].save(OUT / f"{out_name}.png")

    sc, objs = base_scene()
    ref_sign = Img.load(OUT / "_ref_sign_yeoksam.png")

    # 역 전용 꾸밈이 '교체'하는 기존 물건(맵에서 뺀다): 오른쪽 출구 자리의 화분, 아래 보도 왼쪽 자전거 거치대
    replaced = {("planter_tree", 416, 128), ("bike_rack", 96, 272)}
    draw = []
    for o in objs:
        if (o["name"], o["x"], o["y"]) in replaced:
            continue
        im = Img.load(ASSETS / "decor" / f"{o['name']}.png")
        draw.append((o["y"] + im.h, 0, im, o["x"], o["y"]))

    layout = []

    def add(name, im, x, y, note, block=True):
        draw.append((y + im.h, 1, im, x, y))
        layout.append({"name": name, "x": x, "y": y, "w": im.w, "h": im.h, "depth_y": y + im.h, "block_base": block, "note": note})

    # 역 출구 2곳(번호판은 장소별로 코드가 덧그림: 몸통 위 가운데, 몸통 좌표 +16, +0)
    # 왼쪽(3번) = 코드로 그린 A안, 오른쪽(4번) = PixelLab B안(윗면 빈 표지판 자리에 번호를 코드로 칠함). 한 목업에서 두 안을 비교한다
    alt_exit = alts["alt_exit"]
    paint_alt_exit_sign(alt_exit, "4")
    add("station_exit", sprites["st_exit"], 16, 96, "A안(코드) 출구 48x48 — 밑동 3칸(1행)만 막는다, 번호 '3'은 번호판 덧그림")
    add("station_exit", alt_exit, 384, 96, "B안(PixelLab) 출구 48x48 — 밑동 3칸, 번호 '4'는 빈 표지판에 코드로 칠함. 기존 화분(416,128)을 대신함")
    # 소품
    add("guide_pillar", sprites["st_guide_pillar"], 64, 112, "역 안내 기둥(노선 색 띠는 코드, 역삼=2호선 초록)")
    add("ticket_machine", alts["alt_ticket_machine"], 336, 96, "승차권 판매기(B안 PixelLab 16x32; A안 코드 st_ticket_machine도 시트에 있음)")
    add("card_charger", sprites["st_card_charger"], 352, 96, "교통카드 충전기")
    add("elevator", sprites["st_elevator"], 288, 96, "엘리베이터 유리 박스(밑동 2칸)")
    add("bike_dock", sprites["st_bike_dock"], 96, 272, "공공자전거 거치대(기존 bike_rack 대체, 밑동 3칸)")
    add("vent", sprites["st_vent"], 304, 272, "지하철 환기구(밑동 2칸)")
    for _, _, im, x, y in sorted(draw, key=lambda t: (t[0], t[1])):
        sc.blit(im, x, y)
    # 출구 번호판: 몸통 윗면 가운데(걸이 자리)에 얹는다. 몸통과 같은 depth라 지붕 위로 보인다
    p = plates["3"]  # A안 출구만(B안은 몸통 안 표지판에 칠해져 있음)
    sc.blit(p, 16 + 24 - p.w // 2, 96)
    # 이름판: 슬롯(112,64,176,80)의 아래 가운데에 붙는다(클라이언트와 같은 위치)
    sc.blit(ref_sign, 112 + (176 - ref_sign.w) // 2, 144 - ref_sign.h)
    layout.append({"name": "place_sign", "x": 112, "y": 64, "w": 176, "h": 80, "note": "이름판 슬롯(기존 그대로). 목업 판 = 역삼 221(강남 ← → 선릉), 144x65"})
    sc.save(OUT / "_mock_station_1x.png")
    sc.scaled(3).save(OUT / "_mock_station.png")
    (OUT / "layout.json").write_text(json.dumps({"map": [30, 20], "tile": 16, "base": "station_cross variant 0 (gangnam_plaza.json)",
                                                  "replaces": [{"name": n, "x": x, "y": y} for n, x, y in sorted(replaced)],
                                                  "objects": layout}, ensure_ascii=False, indent=1))

    # 확인 시트(4배): A안(코드) 한 줄 + B안(PixelLab) 한 줄. 아래 맞춤
    rows = [
        [sprites[n] for n in ("st_exit", "st_guide_pillar", "st_ticket_machine", "st_card_charger", "st_elevator", "st_bike_dock", "st_vent")] + list(plates.values()),
        [alts[k] for k in ("alt_exit", "alt_ticket_machine")],
    ]
    W = 20 + max(sum(im.w + 10 for im in r) for r in rows)
    sh = Img(W, 2 * 58 + 6, (192, 190, 176, 255))
    for ri, r in enumerate(rows):
        x = 10
        for im in r:
            sh.blit(im, x, ri * 58 + 4 + (50 - im.h))
            x += im.w + 10
    sh.scaled(4).save(OUT / "_sheet_station.png")


if __name__ == "__main__":
    main()

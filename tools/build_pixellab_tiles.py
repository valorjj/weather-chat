#!/usr/bin/env python3
"""PixelLab 생성 원본으로 강남역 사거리 광장 타일셋·장식 그림을 조립한다 (ADR-042·046). 표준 라이브러리만 사용, 결정적 출력.

실행: python3 tools/build_pixellab_tiles.py   (그 뒤 python3 tools/gen_placeholder_assets.py 로 맵 JSON 갱신)

입력:
  tools/third_party/pixellab_city/tileset_sidewalk_road.json: PixelLab GET /tilesets 응답. tiles[].image.base64(PNG 16x16),
    corners{NW,NE,SW,SE} = 'lower'|'upper'. 'lower' = 보도블록, 'upper' = 차도.
  tools/third_party/pixellab_plaza/sign.png: 게시판 표지판(투명 16x16)
  tools/third_party/pixellab_city/{bldg_a,bldg_b,bldg_c,station_exit,streetlight,bench,bus_stop,planter_tree,trash_bin}.png: 여러 칸 장식 그림
출력:
  client/public/assets/tiles/plaza_tiles.png (16x16 타일 34개 가로 배열 = 544x16)
    gid-1: 0~15 Wang 바닥 타일, 인덱스 = NW*8 + NE*4 + SW*2 + SE (코너가 보도블록이면 1) — 0 전부 차도, 15 전부 보도블록,
           16 횡단보도(차도 + 세로 흰 줄, 4px 주기라 칸 경계에서 이어진다), 17 중앙선(차도 + 노란 점선, 16px 주기),
           18 게시판 표지판(투명 오버레이, decor 레이어).
  client/public/assets/decor/*.png: 위 장식 그림을 그대로 복사 (맵 objects의 decor_image 오브젝트가 쓴다, 02-architecture §4.1)
순서가 바뀌면 gen_placeholder_assets.py·manifest·테스트·docs/06을 함께 고친다.
"""
import base64
import json
import struct
import zlib
from pathlib import Path

from map_variants import STATION_CROSS_VARIANTS, suffix

ROOT = Path(__file__).resolve().parent.parent
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
PLAZA = ROOT / "tools" / "third_party" / "pixellab_plaza"
# 같은 이름의 decor를 다른 원본 파일로 만든다(ADR-055: 긴 벤치·넓은 버스 정류장, 옛 원본은 보관)
DECOR_SOURCE = {"bench": "bench_long", "bus_stop": "bus_stop_wide"}
DECOR_OUT = ROOT / "client" / "public" / "assets" / "decor"
DECOR_NAMES = ["street_row", "foot_strip", "streetlight", "bench", "bench_metal", "bus_stop", "planter_tree", "trash_bin", "traffic_light", "traffic_light_y", "traffic_light_r", "street_tree", "bike_rack", "vending", "postbox", "bus_blue", "bus_green", "bus_red2", "taxi", "taxi_sign", "taxi_side"]
OUT = ROOT / "client" / "public" / "assets" / "tiles" / "plaza_tiles.png"
CORNER_BIT = {"NW": 8, "NE": 4, "SW": 2, "SE": 1}
PAVING_NAME = "lower"
STRIPE_COLOR = (212, 210, 200, 255)  # 살짝 바랜 회백색
LINE_COLOR = (226, 178, 50, 255)


# 불투명 배경으로 생성된 그림 중 가장자리에 흰 여백이 붙은 것(카페·편의점 빌딩): 테두리에서 이어진
# 거의 흰 픽셀을 투명으로 바꿔 주변 빌딩·보도와 어울리게 한다 (ADR-046 후속, 2026-12-09 사용자 피드백)
MATTE_CLEANUP = {"bldg_a", "bldg_b"}  # 옛 빌딩 3동(ADR-054에서 street_row로 교체, 원본은 보관)
STREET = CITY / "street_candidates"
MATTE_MIN = 232


def clear_border_matte(px):
    h, w = len(px), len(px[0])
    px = [[tuple(c) if len(c) == 4 else (*c, 255) for c in row] for row in px]
    white = lambda c: min(c[:3]) >= MATTE_MIN and c[3] > 0
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    seen = set()
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < w and 0 <= y < h) or not white(px[y][x]):
            continue
        seen.add((x, y))
        px[y][x] = (0, 0, 0, 0)
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return px


def read_png(data, size=(16, 16)):
    """8비트 RGBA(6)·RGB(2) PNG → 픽셀 2차원 리스트."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat = 8, b""
    while pos < len(data):
        ln, = struct.unpack(">I", data[pos:pos + 4])
        tag, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", body)
        elif tag == b"IDAT":
            idat += body
    assert bd == 8 and il == 0 and ct in (2, 6), (bd, ct, il)
    ch = 4 if ct == 6 else 3
    raw, stride, prev, p, px = zlib.decompress(idat), w * ch, bytearray(w * ch), 0, []
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + w * ch])
        p += 1 + stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b = prev[i]
            c = prev[i - ch] if i >= ch else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else (b if pb <= pc else c))) & 255
        prev = line
        px.append([tuple(line[x * ch:x * ch + ch]) + ((255,) if ch == 3 else ()) for x in range(w)])
    assert size is None or (w, h) == size, (w, h)
    return px


def write_png(path, width, height, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b, a in row:
            raw += bytes((r, g, b, a))

    def chunk(tag, data):
        b = tag + data
        return struct.pack(">I", len(data)) + b + struct.pack(">I", zlib.crc32(b) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def make_street(name, facade="F3_wide2", sky=2, strip="A"):
    """ADR-054: 이어진 거리 그림. street_row(480x64) = 스카이라인(y0~32, 뒤) + 외벽(y16~64, 앞).
    foot_strip(480x16) = 발밑 띠(480x8)를 윗줄에 두고 아래 8px은 투명(보도 타일이 그대로 보임).
    기본값(F3·하늘2·띠A)이 변형 0 = 지금 강남 그림이다(ADR-100)."""
    if name == "street_row":
        sky_px = read_png((STREET / f"skyline_{sky}_480x32.png").read_bytes(), size=(480, 32))
        fac = read_png((STREET / f"facade_{facade}.png").read_bytes(), size=(480, 48))
        out = [[(0, 0, 0, 0)] * 480 for _ in range(64)]
        out[0:32] = [row[:] for row in sky_px]
        out[16:64] = [row[:] for row in fac]  # 외벽은 완전 불투명이라 그대로 덮는다
        return out
    strip_px = read_png((STREET / f"footstrip_{strip}_480x8.png").read_bytes(), size=(480, 8))
    return [row[:] for row in strip_px] + [[(0, 0, 0, 0)] * 480 for _ in range(8)]


CW_ROWS = range(12, 17)  # 횡단보도가 깔리는 맵 행(12·16은 절반이 보도블록인 경계 칸)
CW_BASE = {12: 12, 13: 0, 14: 0, 15: 0, 16: 3}  # 행 -> 바탕 Wang 타일 인덱스
CW_ROAD_Y = (204, 261)  # 12행 y12 ~ 16행 y5: 연석부터 연석까지 차도 픽셀(행*16+칸 안 y). 이 안에만 칠한다
CW_BAR_START, CW_BAR_H, CW_GAP_H, CW_BARS = 207, 4, 4, 7  # 막대 4px + 틈 4px 7줄 -> 위아래 여백 3px씩
CW_MARGIN = 3  # 횡단보도 폭(4칸 64px) 좌우 여백


def make_crosswalk(road, row, colkind):
    """ADR-062: 횡단보도 한 칸. 도로가 가로로 달리므로 흰 막대는 가로로 길고, 세로로 4px 막대+4px 틈을 쌓는다.
    row = 맵 행(12~16), colkind = 0 왼쪽 끝 / 1 가운데 / 2 오른쪽 끝(좌우 여백 3px). 차도 픽셀에만 칠해 연석은 그대로 둔다."""
    t = [row_[:] for row_ in road]
    for y in range(16):
        gy = row * 16 + y
        if not CW_ROAD_Y[0] <= gy <= CW_ROAD_Y[1]:
            continue
        k, r = divmod(gy - CW_BAR_START, CW_BAR_H + CW_GAP_H)
        if gy < CW_BAR_START or k >= CW_BARS or r >= CW_BAR_H:
            continue
        for x in range(16):
            if (colkind == 0 and x < CW_MARGIN) or (colkind == 2 and x >= 16 - CW_MARGIN):
                continue
            t[y][x] = STRIPE_COLOR
    return t


def make_centerline(road):
    """차도 타일 가운데에 노란 점선 2px: 8px 그림 + 8px 틈(16px 주기)."""
    t = [row[:] for row in road]
    for y in (7, 8):
        for x in range(8):
            t[y][x] = LINE_COLOR
    return t


def main():
    tiles = [None] * 16
    for t in json.loads((CITY / "tileset_sidewalk_road.json").read_text())["tileset"]["tiles"]:
        idx = sum(bit for k, bit in CORNER_BIT.items() if t["corners"][k] == PAVING_NAME)
        assert tiles[idx] is None, f"코너 패턴 중복: {idx}"
        tiles[idx] = read_png(base64.b64decode(t["image"]["base64"]))
    assert all(t is not None for t in tiles), "Wang 타일 16개가 모두 있어야 한다"
    sign = read_png((PLAZA / "sign.png").read_bytes())
    # 16: 옛 횡단보도 자리(가운데 칸 14행 모양으로 대체, 맵은 쓰지 않음), 17 중앙선, 18 표지판, 19~33 횡단보도 (행 12~16) x (왼끝·가운데·오른끝)
    tiles += [make_crosswalk(tiles[0], 14, 1), make_centerline(tiles[0]), sign]
    tiles += [make_crosswalk(tiles[CW_BASE[r]], r, c) for r in CW_ROWS for c in range(3)]
    out = [[(0, 0, 0, 0)] * (16 * len(tiles)) for _ in range(16)]
    for i, t in enumerate(tiles):
        for y in range(16):
            out[y][i * 16:(i + 1) * 16] = t[y]
    write_png(OUT, 16 * len(tiles), 16, out)
    print(f"wrote {OUT.relative_to(ROOT)} ({16 * len(tiles)}x16)")
    DECOR_OUT.mkdir(parents=True, exist_ok=True)
    for n in DECOR_NAMES:
        if n in ("street_row", "foot_strip"):
            px = make_street(n)
            write_png(DECOR_OUT / f"{n}.png", len(px[0]), len(px), px)
            continue
        src = (CITY / f"{DECOR_SOURCE.get(n, n)}.png").read_bytes()
        if n in MATTE_CLEANUP:
            px = clear_border_matte(read_png(src, size=None))
            write_png(DECOR_OUT / f"{n}.png", len(px[0]), len(px), px)
        else:
            (DECOR_OUT / f"{n}.png").write_bytes(src)
    print(f"copied {len(DECOR_NAMES)} decor images to {DECOR_OUT.relative_to(ROOT)}")
    # station_cross 변형별 거리 그림 (ADR-100): 변형 0은 위 street_row·foot_strip 그대로, 1~ 은 _v{n} 접미사
    for v, facade, sky, strip, _layout in STATION_CROSS_VARIANTS:
        if v == 0:
            continue
        for n, kw in (("street_row", {"facade": facade, "sky": sky}), ("foot_strip", {"strip": strip})):
            px = make_street(n, **kw)
            write_png(DECOR_OUT / f"{n}{suffix(v)}.png", len(px[0]), len(px), px)
    print(f"wrote {2 * (len(STATION_CROSS_VARIANTS) - 1)} variant street images")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""PixelLab 생성 원본으로 광장 타일셋을 조립한다 (ADR-042). 표준 라이브러리만 사용, 결정적 출력.

실행: python3 tools/build_pixellab_tiles.py   (그 뒤 python3 tools/gen_placeholder_assets.py 로 맵 JSON 갱신)

입력: tools/third_party/pixellab_plaza/{tileset_grass_paving.json, tree.png, sign.png}
  - tileset JSON: PixelLab GET /tilesets 응답. tiles[].image.base64(PNG 16x16), corners{NW,NE,SW,SE} = 'lower'|'upper'.
    'lower' = 보도블록, 'upper' = 잔디로 렌더링된다(확인함).
출력: client/public/assets/tiles/plaza_tiles.png (16x16 타일 19개 가로 배열 = 304x16)
타일 순서(gid-1): 0~15 Wang 바닥 타일, 인덱스 = NW*8 + NE*4 + SW*2 + SE (코너가 보도블록이면 1) — 0 전부 잔디, 15 전부 보도블록,
                 16 나무(투명 오버레이), 17 표지판(투명 오버레이), 18 나무 그림자(반투명, 나무 바로 아래 칸의 맨 윗줄).
16~18은 맵 decor 레이어에서 바닥 위에 겹친다. 순서가 바뀌면 gen_placeholder_assets.py·manifest·테스트·docs/06을 함께 고친다.
"""
import base64
import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "third_party" / "pixellab_plaza"
OUT = ROOT / "client" / "public" / "assets" / "tiles" / "plaza_tiles.png"
CORNER_BIT = {"NW": 8, "NE": 4, "SW": 2, "SE": 1}
PAVING_NAME = "lower"


def read_png(data):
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
    assert (w, h) == (16, 16), (w, h)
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


def make_shadow(tree):
    """나무 밑동 그림자 한 줄: 나무 맨 아래 불투명 줄의 가로 범위(양쪽 1px 안쪽)에 외곽선색 반투명 띠."""
    rows = [y for y in range(16) if any(p[3] > 0 for p in tree[y])]
    xs = [x for x in range(16) if tree[rows[-1]][x][3] > 0]
    lo, hi = min(xs), max(xs)
    t = [[(0, 0, 0, 0)] * 16 for _ in range(16)]
    for x in range(max(lo - 1, 0), min(hi + 2, 16)):
        t[0][x] = (0x3F, 0x26, 0x31, 150)
    return t


def main():
    tiles = [None] * 16
    for t in json.loads((SRC / "tileset_grass_paving.json").read_text())["tileset"]["tiles"]:
        idx = sum(bit for k, bit in CORNER_BIT.items() if t["corners"][k] == PAVING_NAME)
        assert tiles[idx] is None, f"코너 패턴 중복: {idx}"
        tiles[idx] = read_png(base64.b64decode(t["image"]["base64"]))
    assert all(t is not None for t in tiles), "Wang 타일 16개가 모두 있어야 한다"
    tree = read_png((SRC / "tree.png").read_bytes())
    sign = read_png((SRC / "sign.png").read_bytes())
    tiles += [tree, sign, make_shadow(tree)]
    out = [[(0, 0, 0, 0)] * (16 * len(tiles)) for _ in range(16)]
    for i, t in enumerate(tiles):
        for y in range(16):
            out[y][i * 16:(i + 1) * 16] = t[y]
    write_png(OUT, 16 * len(tiles), 16, out)
    print(f"wrote {OUT.relative_to(ROOT)} ({16 * len(tiles)}x16)")


if __name__ == "__main__":
    main()

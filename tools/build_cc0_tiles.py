#!/usr/bin/env python3
"""Kenney Tiny Town(CC0)에서 광장 타일셋을 조립한다 (ADR-032). 표준 라이브러리만 사용, 결정적 출력.

입력:  tools/third_party/kenney_tiny_town/tilemap_packed.png  (16x16, 간격 없음, 12열 x 11행)
출력:  client/public/assets/tiles/placeholder_tiles.png       (16x16 타일 5개 가로 배열 = 80x16)
규격(파일명·크기·타일 순서)은 docs/06-assets-2d.md 그대로라 맵 JSON은 바뀌지 않는다.
타일 순서(gid-1): 0 광장 바닥, 1 바깥 잔디밭, 2 외곽 벽(수풀), 3 화단(충돌 장식), 4 현황판.
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "third_party" / "kenney_tiny_town" / "tilemap_packed.png"
OUT = ROOT / "client" / "public" / "assets" / "tiles" / "placeholder_tiles.png"
COLS = 12

def read_png(path):
    d=open(path,'rb').read(); assert d[:8]==b'\x89PNG\r\n\x1a\n'
    pos=8; idat=b''; plte=None; trns=None
    while pos<len(d):
        ln,=struct.unpack('>I',d[pos:pos+4]); tag=d[pos+4:pos+8]; body=d[pos+8:pos+8+ln]; pos+=12+ln
        if tag==b'IHDR': w,h,bd,ct,_,_,il=struct.unpack('>IIBBBBB',body)
        elif tag==b'IDAT': idat+=body
        elif tag==b'PLTE': plte=body
        elif tag==b'tRNS': trns=body
    assert bd==8 and il==0, (bd,il)
    ch={6:4,2:3,0:1,3:1,4:2}[ct]; raw=zlib.decompress(idat); stride=w*ch; out=[]; prev=bytearray(stride); p=0
    for y in range(h):
        f=raw[p]; line=bytearray(raw[p+1:p+1+stride]); p+=1+stride
        for i in range(stride):
            a=line[i-ch] if i>=ch else 0; b=prev[i]; c=prev[i-ch] if i>=ch else 0
            if f==1: line[i]=(line[i]+a)&255
            elif f==2: line[i]=(line[i]+b)&255
            elif f==3: line[i]=(line[i]+((a+b)>>1))&255
            elif f==4:
                pa=abs(b-c); pb=abs(a-c); pc=abs(a+b-2*c)
                pr=a if pa<=pb and pa<=pc else (b if pb<=pc else c)
                line[i]=(line[i]+pr)&255
        out.append(line); prev=line
    px=[]
    for line in out:
        row=[]
        for x in range(w):
            if ct==6: row.append(tuple(line[x*4:x*4+4]))
            elif ct==2: row.append(tuple(line[x*3:x*3+3])+(255,))
            elif ct==3:
                i=line[x]; row.append(tuple(plte[i*3:i*3+3])+((trns[i] if trns and i<len(trns) else 255),))
            else: raise SystemExit('ct %d'%ct)
        px.append(row)
    return w,h,px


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


def tile(px, idx):
    r, c = divmod(idx, COLS)
    return [[px[r * 16 + y][c * 16 + x] for x in range(16)] for y in range(16)]


def over(base, top):
    """투명 배경 타일(top)을 base 위에 합성."""
    return [[t if t[3] == 255 else b for b, t in zip(brow, trow)] for brow, trow in zip(base, top)]


# Kenney 타일 번호(packed 시트, 행*12+열)
GRASS, STONE_PLATE = 0, 109
BUSH, SMALL_TREE, SIGNPOST = 5, 28, 83


def main():
    _, _, px = read_png(str(SRC))
    grass = tile(px, GRASS)
    stone = tile(px, STONE_PLATE)
    tiles = [
        stone,                                  # TILE_FLOOR: 광장 바닥
        grass,                                  # TILE_SIDEWALK: 바깥 잔디밭(걸을 수 있음)
        over(grass, tile(px, BUSH)),            # TILE_WALL: 외곽 수풀
        over(grass, tile(px, SMALL_TREE)),      # TILE_FLOWERBED: 화단(작은 나무)
        over(stone, tile(px, SIGNPOST)),        # TILE_BOARD: 현황판
    ]
    out = [[(0, 0, 0, 0)] * (16 * len(tiles)) for _ in range(16)]
    for i, t in enumerate(tiles):
        for y in range(16):
            out[y][i * 16:(i + 1) * 16] = t[y]
    write_png(OUT, 16 * len(tiles), 16, out)
    print(f"wrote {OUT.relative_to(ROOT)} ({16 * len(tiles)}x16)")


if __name__ == "__main__":
    main()

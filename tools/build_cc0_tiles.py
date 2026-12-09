#!/usr/bin/env python3
"""Kenney Tiny Town(CC0)에서 광장 타일셋을 조립한다 (ADR-032). 표준 라이브러리만 사용, 결정적 출력.

입력:  tools/third_party/kenney_tiny_town/tilemap_packed.png  (16x16, 간격 없음, 12열 x 11행)
출력:  client/public/assets/tiles/placeholder_tiles.png       (16x16 타일 6개 가로 배열 = 96x16)
파일명·타일 크기·앞 5칸 순서는 docs/06-assets-2d.md 그대로이고, 6번째 칸(그림자)과 맵 decor 레이어는 ADR-032 추가분이다.
타일 순서(gid-1): 0 광장 바닥(포장석, 자체 제작), 1 바깥 잔디밭, 2 외곽 벽(수풀, 잔디 배경 포함),
3 작은 나무(투명 배경 오버레이), 4 현황판 표지판(투명 배경 오버레이), 5 나무 그림자(반투명, 나무 바로 아래 칸에 놓는다).
3~5는 맵의 decor 레이어에서 바닥·잔디 위에 겹쳐 그린다.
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
GRASS = 0
BUSH, SMALL_TREE, SIGNPOST = 5, 28, 83


PAVING = {  # 포장석 팔레트 (Tiny Town 청회색 계열)
    "L": (0xC0, 0xCB, 0xDC, 255), "S": (0x8C, 0x9C, 0xB5, 255), "W": (0xE6, 0xEC, 0xF5, 255),
}


def make_paving():
    """16x16 포장석: 8x8 판석 2줄을 반 칸씩 엇갈려 깐 모양(이음매·모서리 하이라이트). 이어 붙여도 이음매가 맞는다."""
    t = [[PAVING["L"]] * 16 for _ in range(16)]
    for y in range(16):
        t[y][7 if y < 8 else 3] = PAVING["S"]       # 세로 이음매 (줄마다 엇갈림)
        t[y][15 if y < 8 else 11] = PAVING["S"]
    for x in range(16):
        t[7][x] = PAVING["S"]                        # 가로 이음매
        t[15][x] = PAVING["S"]
    for x0, y0 in ((0, 0), (8, 0), (4, 8), (12, 8)):  # 판석 좌상단 하이라이트
        for k in range(2):
            t[y0][(x0 + k) % 16] = PAVING["W"]
        t[y0 + 1][x0 % 16] = PAVING["W"]
    for x, y in ((4, 3), (12, 4), (2, 11), (9, 12), (14, 10)):  # 잔 얼룩
        t[y][x] = PAVING["S"]
    return t


def make_shadow():
    """나무 밑동 그림자 한 줄: 타일 맨 윗줄(나무가 선 칸의 바로 아래 칸)에 외곽선색 반투명 띠."""
    t = [[(0, 0, 0, 0)] * 16 for _ in range(16)]
    for x in range(2, 14):
        t[0][x] = (0x3F, 0x26, 0x31, 150)
    return t


def main():
    _, _, px = read_png(str(SRC))
    grass = tile(px, GRASS)
    tiles = [
        make_paving(),                          # TILE_FLOOR: 광장 바닥(포장석)
        grass,                                  # TILE_SIDEWALK: 바깥 잔디밭(걸을 수 있음)
        over(grass, tile(px, BUSH)),            # TILE_WALL: 외곽 수풀
        tile(px, SMALL_TREE),                   # 투명 오버레이: 작은 나무 (decor 레이어)
        tile(px, SIGNPOST),                     # 투명 오버레이: 현황판 표지판 (decor 레이어)
        make_shadow(),                          # 반투명 그림자: 나무 바로 아래 칸 (decor 레이어)
    ]
    out = [[(0, 0, 0, 0)] * (16 * len(tiles)) for _ in range(16)]
    for i, t in enumerate(tiles):
        for y in range(16):
            out[y][i * 16:(i + 1) * 16] = t[y]
    write_png(OUT, 16 * len(tiles), 16, out)
    print(f"wrote {OUT.relative_to(ROOT)} ({16 * len(tiles)}x16)")


if __name__ == "__main__":
    main()

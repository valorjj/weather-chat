#!/usr/bin/env python3
"""[대체됨: ADR-044 PixelLab 소품] 날씨 소품 6종 + 거치대 받침을 Tiny Town 화풍으로 직접 그린 16x16 아이콘으로 만든다 (표준 라이브러리만, 결정적 출력).

외부 에셋을 복사하지 않은 자체 제작 도트이며, 색만 Kenney Tiny Town(CC0)에서 쓰는 팔레트(외곽선 #3f2631 등)를 따른다.
출력: client/public/assets/props/{umbrella,muffler,gloves,light_jacket,heavy_coat,mask_tissue,stand}.png (docs/06 §2 파일명·16x16 투명)
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "client" / "public" / "assets" / "props"

PAL = {
    ".": (0, 0, 0, 0),
    "O": (0x3F, 0x26, 0x31, 255),  # 외곽선
    "r": (0xE8, 0x45, 0x37, 255), "R": (0xFF, 0x70, 0x6D, 255),  # 빨강 / 밝은 빨강
    "b": (0x00, 0x9A, 0xDC, 255), "B": (0x6F, 0xCF, 0xF5, 255),  # 파랑 / 밝은 파랑
    "g": (0x47, 0x9F, 0x4A, 255), "G": (0x84, 0xC6, 0x69, 255),  # 초록 / 밝은 초록
    "n": (0xBD, 0x6C, 0x4A, 255), "N": (0xEA, 0xA5, 0x6C, 255), "d": (0x76, 0x3B, 0x36, 255),  # 갈색 / 밝은 갈색 / 어두운 갈색
    "s": (0x5A, 0x69, 0x88, 255), "S": (0x8C, 0x9C, 0xB5, 255), "L": (0xC0, 0xCB, 0xDC, 255),  # 청회색 3단계
    "w": (255, 255, 255, 255),
    "y": (0xF4, 0xB4, 0x1B, 255),  # 노랑(단추)
}

ART = {
    # 파란 우산: 반원 갓 + 살 + 갈고리 손잡이
    "umbrella": [
        "................",
        "......OOOO......",
        "....OOBBbbOO....",
        "...OBBbbbbbbO...",
        "..OBbbbObbbbbO..",
        ".OBbbbbObbbbbbO.",
        ".ObbbbbObbbbbbO.",
        "OObOObbObbOObbOO",
        "O.OO.OOOOO.OO.O.",
        ".......On.......",
        ".......On.......",
        ".......On.......",
        "...OOO.On.......",
        "..On.On.On......",
        "...OOOOOO.......",
        "................",
    ],
    # 빨간 목도리: 줄무늬 띠 + 오른쪽으로 길게 늘어진 꼬리(술 장식)와 짧은 꼬리
    "muffler": [
        "................",
        "................",
        "...OOOOOOOOOO...",
        "..OrRRrrrrrrrO..",
        "..OrrrrrrrrrrO..",
        "..OwwwwwwwwwwO..",
        "..OrrrrrrrrrrO..",
        "..OOOrrOOOrrrO..",
        "....OrrO.OrrrO..",
        "....OwwO.OwwwO..",
        "....OrrO.OrrrO..",
        "....OrrO.OrrrO..",
        ".....OOO.OwwwO..",
        ".........OrOrO..",
        "..........O.O...",
        "................",
    ],
    # 주황색 벙어리장갑 한 쌍(엄지 포함) + 파란 손목 단
    "gloves": [
        "................",
        "...OO.....OO....",
        "..OnNO...ONnO...",
        "..OnNO...ONnO...",
        ".OOnNNO.ONNnOO..",
        ".OnnNNO.ONNnnO..",
        ".OnnnNnOnNnnnO..",
        ".OnnnnnOnnnnnO..",
        "..OnnnnOnnnnO...",
        "..OOOOOOOOOOO...",
        "..ObbbbOObbbO...",
        "..ObBbbOObBbO...",
        "..ObbbbOObbbO...",
        "...OOOO..OOOO...",
        "................",
        "................",
    ],
    # 초록 얇은 겉옷(바람막이): 지퍼와 칼라, 소매
    "light_jacket": [
        "................",
        "....OOO..OOO....",
        "...OgGO..OGgO...",
        "..OOgGOOOOGgOO..",
        ".OggGgOwwOgGggO.",
        ".OgGggOwwOggGgO.",
        ".OggggOwwOggggO.",
        ".OggggOwwOggggO.",
        ".OggggOwwOggggO.",
        ".OOggOOwwOOggOO.",
        "..OgOOgwwgOOgO..",
        "..OnOOggggOOnO..",
        "..OOOOggggOOOO..",
        "......OOOO......",
        "................",
        "................",
    ],
    # 두꺼운 외투: 청회색 + 흰 털 칼라, 노란 단추 두 줄
    "heavy_coat": [
        "................",
        "....OOOOOOOO....",
        "...OwLwwwwLwO...",
        "..OOwwwLLwwwOO..",
        ".OssOLwwwwLOssO.",
        ".OsSsOyOOySsssO.",
        ".OsSssOyOysSssO.",
        ".OssssOyOyssssO.",
        ".OssssOyOyssssO.",
        ".OOssssOOsssOOO.",
        "..OSssssssssSO..",
        "..OssssOOssssO..",
        "..OssssOOssssO..",
        "..OOOOOOOOOOOO..",
        "................",
        "................",
    ],
    # 마스크/휴지: 흰 주름 마스크 + 귀 끈
    "mask_tissue": [
        "................",
        "................",
        "................",
        "..OO..........OO",
        ".O.O.OOOOOOOO.O.",
        ".O.OOwwwwwwwwOO.",
        ".O.OLLLLLLLLLOO.",
        ".O.OwwwwwwwwwO.O",
        ".O.OLLLLLLLLLO.O",
        "..OOwwwwwwwwwOO.",
        "...OOLLLLLLLOO..",
        ".....OOOOOOO....",
        "................",
        "................",
        "................",
        "................",
    ],
    # 거치대 받침: 나무 그루터기 받침 (소품이 위에 겹쳐도 보이도록 y 9~14에 그린다)
    "stand": [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "..OOOOOOOOOOOO..",
        ".OnNNNNNNNNNNnO.",
        ".OnnnnnnnnnnnnO.",
        ".OOddddddddddOO.",
        "..OdnnnnnnnndO..",
        "..OOOOOOOOOOOO..",
        "................",
    ],
}


def write_png(path, width, height, pixels):
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b, a in row:
            raw += bytes((r, g, b, a))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    for name, rows in ART.items():
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
        write_png(OUT / f"{name}.png", 16, 16, [[PAL[c] for c in r] for r in rows])
    print(f"wrote {len(ART)} props to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    if "--force" not in sys.argv:
        raise SystemExit("PixelLab 소품(ADR-044, tools/third_party/pixellab_props/)으로 대체됨. 덮어쓰려면 --force")
    main()

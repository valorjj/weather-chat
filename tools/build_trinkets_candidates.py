#!/usr/bin/env python3
"""T79: 소품 시안 원본(raw_*.png 96x64, 32px 칸 3x2)을 16x16 투명 PNG 6종 x 화풍별로 잘라 다듬고 비교 시트를 만든다 (Pillow).
다듬기: 칸 안 그림의 경계 상자를 잘라 가장 긴 변이 16을 넘으면 16으로 줄이고(면적 평균) 알파를 0/255로 자르며,
색은 원본 시트의 색만 쓰도록 가장 가까운 색으로 되돌린다(번짐 없음). 16x16 가운데 아래쪽 정렬.
결과: a|b|c/<키>.png, compare_sheet.png (PixelLab 호출 없음)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "tools" / "third_party" / "trinkets_candidates"
CHAR = ROOT / "client" / "public" / "assets" / "characters" / "m_0.png"
KEYS = ["bungeoppang", "tangerine", "snowman", "raincoat", "coffee", "clover"]
LABEL = {"bungeoppang": "붕어빵", "tangerine": "귤", "snowman": "눈사람", "raincoat": "노란 우비", "coffee": "커피", "clover": "네잎클로버"}
RAW = {"a": "raw_a_try1.png", "b": "raw_b_try2.png", "c": "raw_c_try2.png"}
TITLE = {"a": "A 기존 날씨 소품 화풍(입체 음영·검정 외곽)", "b": "B 둥근 파스텔 치비풍(갈색 외곽)", "c": "C 평면 스티커풍(굵은 검정 외곽)"}


def fit16(cell):
    cell = cell.convert("RGBA")
    pal = {px for px in cell.getdata() if px[3] > 127}
    bb = cell.getchannel("A").point(lambda a: 255 if a > 127 else 0).getbbox()
    spr = cell.crop(bb)
    w, h = spr.size
    if max(w, h) > 16:
        s = 16 / max(w, h)
        w, h = max(1, round(w * s)), max(1, round(h * s))
        spr = spr.resize((w, h), Image.BOX)
        out = Image.new("RGBA", spr.size)
        for i, px in enumerate(spr.getdata()):
            if px[3] > 127:
                px = min(pal, key=lambda q: sum((q[j] - px[j]) ** 2 for j in range(3)))
                out.putpixel((i % w, i // w), px[:3] + (255,))
        spr = out
    can = Image.new("RGBA", (16, 16))
    can.paste(spr, ((16 - w) // 2, 15 - h if h < 16 else 0))
    return can


def make():
    res = {}
    for s, f in RAW.items():
        raw = Image.open(D / f).convert("RGBA")
        (D / s).mkdir(exist_ok=True)
        res[s] = []
        for i, k in enumerate(KEYS):
            im = fit16(raw.crop(((i % 3) * 32, (i // 3) * 32, (i % 3) * 32 + 32, (i // 3) * 32 + 32)))
            im.save(D / s / f"{k}.png")
            res[s].append(im)
    return res


def floor(w, h, night):
    base, alt = ((38, 44, 66), (34, 40, 60)) if night else ((222, 214, 196), (210, 202, 184))
    im = Image.new("RGBA", (w, h), base)
    d = ImageDraw.Draw(im)
    for y in range(0, h, 16):
        for x in range(0, w, 16):
            if (x // 16 + y // 16) % 2:
                d.rectangle([x, y, x + 15, y + 15], fill=alt)
    return im


def sheet(res):
    S, Z = 4, 4
    cw = 36 * Z  # 사용 미리보기 칸(캐릭터 16 + 소품 16 + 여백)
    W = 6 * cw + 60
    font = ImageFont.truetype("/System/Library/Fonts/AppleSDGothicNeo.ttc", 18)
    small = ImageFont.truetype("/System/Library/Fonts/AppleSDGothicNeo.ttc", 13)
    blockH = 30 + 16 + 4 + 64 + 8 + 128 + 128 + 24
    img = Image.new("RGBA", (W, blockH * len(res) + 10), (245, 245, 245, 255))
    d = ImageDraw.Draw(img)
    ch = Image.open(CHAR).convert("RGBA").crop((0, 0, 16, 32))
    y = 8
    for s, items in res.items():
        d.text((10, y), TITLE[s], fill=(20, 20, 20), font=font)
        y += 30
        d.text((10, y - 4), "1x", fill=(90, 90, 90), font=small)
        for i, it in enumerate(items):
            c = Image.new("RGBA", (16, 16), (200, 200, 200, 255)); c.alpha_composite(it)
            img.paste(c, (50 + i * cw, y))
        y += 20
        d.text((10, y + 24), "4x", fill=(90, 90, 90), font=small)
        for i, it in enumerate(items):
            c = Image.new("RGBA", (16, 16), (200, 200, 200, 255)); c.alpha_composite(it)
            img.paste(c.resize((64, 64), Image.NEAREST), (50 + i * cw, y))
            d.text((50 + i * cw + 70, y + 24), LABEL[KEYS[i]], fill=(60, 60, 60), font=small)
        y += 72
        for night in (False, True):
            d.text((10, y + 4), "밤" if night else "낮", fill=(90, 90, 90), font=small)
            for i, it in enumerate(items):
                t = floor(36, 32, night)
                t.alpha_composite(ch, (3, 0))
                t.alpha_composite(it, (19, 2))  # 머리 높이, 옆에 둥둥
                img.paste(t.resize((cw, 128), Image.NEAREST), (i * cw + 40, y))
            y += 128
        y += 24
    img.convert("RGB").save(D / "compare_sheet.png")


if __name__ == "__main__":
    sheet(make())

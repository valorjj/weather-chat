#!/usr/bin/env python3
"""T81: 제보 보상 소품 24종 본 제작(ADR-165 C-4·C-8, A안 기존 날씨 소품풍). 표준 라이브러리 + Pillow.
 gen <묶음 0~2> [시드]  PixelLab create-image-pro-flash 로 한 장(96x64, 32px 칸 3x2)에 6종 생성 -> raw_b<n>_try<k>.png (누적 CAP=50)
 build                  raw 에서 칸을 잘라 16x16 으로 맞추고 client/public/assets/trinkets/<key>.png 24장 + sheet.png (호출 없음, 결정적)
샘플 6종(bungeoppang 등)은 T79 raw_a_try1.png 를 그대로 재사용. 키·.env 값은 출력하지 않는다. 실제 브랜드·로고·글자 금지.
"""
import base64, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_trinkets_pixellab import call, balance, find_b64  # 호출부 재사용
from build_trinkets_candidates import fit16, floor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "trinkets"
CAND = ROOT / "tools" / "third_party" / "trinkets_candidates"
DEST = ROOT / "client" / "public" / "assets" / "trinkets"
CHAR = ROOT / "client" / "public" / "assets" / "characters"
CAP = 50
EST = 6
STYLE = ("pixel art item icons, 16-bit game style, 1px black-ish dark outline, 3-4 tone shading with highlight and shadow, saturated colors, "
         "same style as the reference icons, no text, no logo, no real brand")
HEAD = ("six separate small items on a plain transparent background arranged in a grid of 3 columns and 2 rows, each item centered in its own 32x32 cell "
        "and only 16 pixels big (a tiny sprite, lots of empty margin around it), ")
BATCHES = [
    (["sweet_potato", "hand_warmer", "hoppang", "mittens", "hot_cocoa", "hotteok"], 8101,
     "top row from left to right: (1) a roasted sweet potato, purple-brown skin cracked open showing yellow flesh, (2) a small red heat pack hand warmer pouch, "
     "(3) a white steamed bun hoppang with a small pleat on top; bottom row from left to right: (4) a pair of red knitted mittens, "
     "(5) a mug of hot cocoa with white marshmallows, (6) a round golden hotteok pancake with brown sugar syrup"),
    (["fishcake", "rain_boots", "clear_umbrella", "rainbow", "snowflake", "rubber_duck"], 8102,
     "top row from left to right: (1) a fishcake skewer, a wooden stick with three folded tan fishcake pieces, (2) a pair of blue rain boots, "
     "(3) a transparent clear umbrella opened, light blue see-through canopy with a wooden handle; bottom row from left to right: "
     "(4) a small rainbow arc with a tiny white cloud at each end, (5) a white and light blue six-armed snowflake crystal, (6) a yellow rubber duck standing in a small blue puddle"),
    (["paw_print", "balloon", "konpeito", "tiny_pot", "lucky_coin", "paper_plane"], 8103,
     "top row from left to right: (1) a pink cat paw print with one big pad and four toe beans, (2) a red balloon with a short string, "
     "(3) three colorful star-shaped sugar candies konpeito in pink yellow and blue; bottom row from left to right: "
     "(4) a tiny terracotta flower pot with a small green sprout, (5) a shiny gold lucky coin with a square hole in the middle, (6) a white folded paper airplane"),
]
SAMPLES = {k: i for i, k in enumerate(["bungeoppang", "tangerine", "snowman", "raincoat", "coffee", "clover"])}  # raw_a_try1 칸
KEYS = ["bungeoppang", "sweet_potato", "hand_warmer", "tangerine", "hoppang", "snowman", "mittens", "hot_cocoa", "hotteok", "fishcake",
        "raincoat", "rain_boots", "clear_umbrella", "rainbow", "snowflake", "rubber_duck",
        "coffee", "paw_print", "clover", "balloon", "konpeito", "tiny_pot", "lucky_coin", "paper_plane"]
LABEL = dict(zip(KEYS, "붕어빵 군고구마 손난로 귤 호빵 눈사람 털장갑 핫초코 호떡 어묵꼬치 노란우비 장화 투명우산 무지개 눈결정 오리 커피 발도장 네잎클로버 풍선 별사탕 작은화분 행운동전 종이비행기".split()))


def gen(i, seed=None):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"balance_start": balance(), "cap": CAP, "calls": []}
    used = sum(c["cost"] for c in m["calls"])
    est = m["calls"][-1]["cost"] if m["calls"] else EST
    if used + est > CAP:
        raise SystemExit(f"누적 상한 {CAP} 초과 예상(지금 {used} + 약 {est}) — 중단")
    keys, s0, desc = BATCHES[i]
    seed = seed if seed is not None else s0
    ref = CAND / "raw_a_try1.png"  # A 샘플 6종(같은 16px 크기·화풍)을 스타일 이미지로
    body = {"description": HEAD + desc + ", " + STYLE, "image_size": {"width": 96, "height": 64}, "seed": seed, "no_background": True,
            "style_image": {"image": {"type": "base64", "base64": base64.b64encode(ref.read_bytes()).decode()}, "size": {"width": 96, "height": 64},
                            "usage_description": "same pixel art style, outline, shading, size and color feel of these icons"}}
    before = balance()
    jid = call("POST", "/create-image-pro-flash", body)["background_job_id"]
    for _ in range(75):
        time.sleep(4)
        r = call("GET", f"/background-jobs/{jid}")
        if r.get("status") in ("completed", "failed"):
            break
    after = balance()
    k = sum(1 for c in m["calls"] if c["batch"] == i) + 1
    b64 = find_b64(r.get("last_response")) if r.get("status") == "completed" else None
    if b64:
        (OUT / f"raw_b{i}_try{k}.png").write_bytes(base64.b64decode(b64))
    req = {a: v for a, v in body.items() if a != "style_image"}
    req["style_image"] = "tools/third_party/trinkets_candidates/raw_a_try1.png"
    m["calls"].append({"batch": i, "try": k, "keys": keys, "endpoint": "/v2/create-image-pro-flash", "request": req, "status": r.get("status"),
                       "balance_before": before, "balance_after": after, "cost": before - after if before - after > 0 else est})
    m["balance_end"] = after
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"batch{i} try{k}: {r.get('status')} 잔액 {before} -> {after} png={'ok' if b64 else 'none'}")


def pick():
    """키 -> (raw 파일, 칸 번호). 묶음별 채택 raw 는 params.json 의 'use' 에서(없으면 try1)."""
    m = json.loads((OUT / "params.json").read_text())
    use = m.get("use", {})
    res = {k: (CAND / "raw_a_try1.png", i) for k, i in SAMPLES.items()}
    for b, (keys, _, _) in enumerate(BATCHES):
        f = OUT / f"raw_b{b}_try{use.get(str(b), 1)}.png"
        for i, k in enumerate(keys):
            res[k] = (f, i)
    return res


def build():
    from PIL import Image, ImageDraw, ImageFont
    DEST.mkdir(parents=True, exist_ok=True)
    src = pick()
    imgs = {}
    for k in KEYS:
        f, i = src[k]
        cell = Image.open(f).convert("RGBA").crop(((i % 3) * 32, (i // 3) * 32, (i % 3) * 32 + 32, (i // 3) * 32 + 32))
        imgs[k] = fit16(cell)
        if imgs[k].getchannel("A").getbbox()[3] < 16:  # 아래쪽 기준선(16행 끝)에 맞춤
            imgs[k] = imgs[k].transform((16, 16), Image.AFFINE, (1, 0, 0, 0, 1, -(16 - imgs[k].getchannel("A").getbbox()[3])), Image.NEAREST)
        imgs[k].save(DEST / f"{k}.png")
    font = ImageFont.truetype("/System/Library/Fonts/AppleSDGothicNeo.ttc", 12)
    ch = Image.open(CHAR / "m_0.png").convert("RGBA").crop((0, 0, 16, 32))
    cw, rows = 100, 4
    sh = Image.new("RGBA", (6 * cw + 20, rows * 100 + 10), (245, 245, 245, 255))
    d = ImageDraw.Draw(sh)
    y = 10
    for r in range(rows):
        for c in range(6):
            k = KEYS[r * 6 + c]
            x = 10 + c * cw
            bg = Image.new("RGBA", (16, 16), (200, 200, 200, 255)); bg.alpha_composite(imgs[k])
            sh.paste(bg, (x, y)); sh.paste(bg.resize((64, 64), Image.NEAREST), (x + 20, y))
            d.text((x, y + 68), f"{k}", fill=(40, 40, 40), font=font)
            d.text((x, y + 82), LABEL[k], fill=(110, 110, 110), font=font)
        y += 100
    out = Image.new("RGBA", (max(sh.width, 12 * 72 + 20), sh.height + 2 * 2 * 64 + 60 + 20), (245, 245, 245, 255))
    out.alpha_composite(sh, (0, 0))
    d = ImageDraw.Draw(out)
    yy = sh.height
    d.text((10, yy), "캐릭터 옆 미리보기(낮·밤, 2x)", fill=(40, 40, 40), font=font)
    yy += 20
    for night in (False, True):
        for half in range(2):
            for c in range(12):
                k = KEYS[half * 12 + c]
                t = floor(36, 32, night); t.alpha_composite(ch, (3, 0)); t.alpha_composite(imgs[k], (19, 2))
                out.paste(t.resize((72, 64), Image.NEAREST), (10 + c * 72, yy))
            yy += 64
    out.convert("RGB").save(OUT / "sheet.png")
    print("ok", len(imgs))


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        gen(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif sys.argv[1] == "build":
        build()

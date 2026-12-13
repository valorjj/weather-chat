#!/usr/bin/env python3
"""T81·T82: 제보 보상 소품 72종 본 제작(ADR-165 C-4·C-8·C-9, A안 기존 날씨 소품풍). 표준 라이브러리 + Pillow.
 gen <묶음 0~12> [시드]  PixelLab create-image-pro-flash 로 한 장(96x64, 32px 칸 3x2)에 6종 생성 -> raw_b<n>_try<k>.png
                         (묶음 0~2 = T81 겨울·비·공통, 3~10 = T82 공통 48종, 11 = T82 손난로·투명우산 다시 그리기 후보 6칸). 누적 상한: T81 CAP=50, T82 CAP=60(묶음 3~ 호출분만 합산)
 build                  raw 에서 칸을 잘라 16x16 으로 맞추고 client/public/assets/trinkets/<key>.png 72장 + sheet_p1~p3.png + sheet_redraw.png (호출 없음, 결정적)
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
CAP = 60  # T82 이번 작업분(묶음 3~) 누적 상한. T81 분(묶음 0~2)은 별도 CAP=50 이었고 합산에서 제외
T82_FROM = 3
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
    # ---- T82 공통 48종(묶음 3~10) ----
    (["kitten", "puppy", "hamster", "chick", "bunny", "penguin"], 8201,
     "top row from left to right: (1) a cute orange tabby kitten sitting, front view, with pointy ears, (2) a cute brown and white puppy sitting with floppy ears, "
     "(3) a round chubby hamster, cream and light brown, with tiny ears; bottom row from left to right: (4) a round yellow baby chick with an orange beak and tiny wings, "
     "(5) a white bunny sitting with two long upright ears with pink inside, (6) a small penguin, black and white with an orange beak and feet"),
    (["teddy_bear", "goldfish_bowl", "hedgehog", "frog", "ladybug", "butterfly"], 8202,
     "top row from left to right: (1) a brown teddy bear sitting with a small red ribbon bow on the neck, (2) a round glass fishbowl with light blue water and an orange goldfish inside, "
     "(3) a cute hedgehog with a brown spiky back and a pale tan face; bottom row from left to right: (4) a cute green frog sitting with big round eyes, "
     "(5) a red ladybug with black spots seen from above, (6) a pink and purple butterfly with open wings"),
    (["strawberry", "cupcake", "donut", "kimbap", "tteokbokki", "ice_cream"], 8203,
     "top row from left to right: (1) a red strawberry with a green leafy top and tiny seeds, (2) a cupcake with pink frosting swirl, a red cherry on top and a brown paper cup, "
     "(3) a round donut with pink icing and colorful sprinkles; bottom row from left to right: (4) a Korean kimbap roll cut slice showing black seaweed outside and a colorful filling of rice, yellow egg, green and orange inside, "
     "(5) a small white bowl of Korean tteokbokki, red-orange spicy rice cakes in red sauce, (6) a soft serve ice cream cone with a swirl of pink and white ice cream in a tan waffle cone"),
    (["macaron", "pudding", "dalgona", "strawberry_milk", "candy", "cherry"], 8204,
     "top row from left to right: (1) a pastel pink macaron with a white cream filling between two round shells, (2) a custard pudding on a small plate with a brown caramel top and a cherry, "
     "(3) a round brown dalgona honeycomb candy with a star shape pressed in the middle; bottom row from left to right: (4) a pink milk carton with a pointed roof top and a small strawberry drawing, no text no logo, "
     "(5) a wrapped candy, round pink and white striped candy with twisted wrapper ends on both sides, (6) a pair of red cherries joined by green stems with one small leaf"),
    (["music_box", "snow_globe", "love_letter", "crown", "ribbon", "gem"], 8205,
     "top row from left to right: (1) a small wooden music box with an open lid and a tiny pink heart, (2) a round glass snow globe on a brown base with a little white snowy scene, "
     "(3) a cream envelope sealed with a red heart; bottom row from left to right: (4) a golden royal crown with three points and small red and blue jewels, "
     "(5) a pink satin ribbon bow with two hanging tails, (6) a sparkling light blue cut diamond gem with white highlights"),
    (["magic_wand", "hourglass", "old_key", "bell", "crystal_ball", "mushroom"], 8206,
     "top row from left to right: (1) a magic wand, a brown stick with a yellow star on top and small sparkles, (2) an hourglass with a brown wooden frame and yellow sand, "
     "(3) an old golden skeleton key with a round bow head; bottom row from left to right: (4) a golden bell with a small clapper, "
     "(5) a purple crystal ball with white sparkles on a small dark gold stand, (6) a red mushroom with white spots and a cream stem"),
    (["cactus", "sunflower", "moon", "shooting_star", "cloud_buddy", "sun_face"], 8207,
     "top row from left to right: (1) a small green cactus in a terracotta pot with a tiny pink flower on top, (2) a sunflower with yellow petals and a brown center on a green stem, "
     "(3) a yellow crescent moon with a tiny sleeping face; bottom row from left to right: (4) a yellow shooting star with a short trailing tail, "
     "(5) a fluffy white cloud with a cute smiling face and two pink cheeks, (6) a round orange sun with a smiling face and small triangle rays around it"),
    (["little_ghost", "lantern", "rocket", "dice", "paper_crane", "kite"], 8208,
     "top row from left to right: (1) a cute little white ghost with two dot eyes and a wavy bottom edge, (2) a red paper lantern with golden caps at the top and bottom and a short tassel, "
     "(3) a small toy rocket, white and red with a blue window and an orange flame; bottom row from left to right: (4) a white six-sided dice shown at an angle with black pips, "
     "(5) a pink origami paper crane with folded wings, (6) a diamond-shaped kite, red and yellow, with a small tail of bows"),
    # 묶음 11: 다시 그리기 후보(손난로 3 + 투명 우산 3). 키는 후보 이름
    (["hand_warmer_a", "hand_warmer_b", "hand_warmer_c", "clear_umbrella_a", "clear_umbrella_b", "clear_umbrella_c"], 8211,
     "top row from left to right: (1) a white rectangular disposable hand warmer heat pack, a pale pink and white rounded rectangle with three small wavy steam lines rising above it, "
     "(2) a rounded square pastel peach heat pack with a heart in the middle and two curly warm steam wisps above it, (3) a flat white rectangle heat pack with orange wavy stripes across it and rising steam; "
     "bottom row from left to right: (4) an opened umbrella with a transparent pale sky blue see-through canopy, blue rib lines visible, white raindrop highlights and a brown curved handle, "
     "(5) a dome-shaped clear umbrella with translucent light cyan canopy, dark outline, a few blue raindrops falling on it and a red handle visible through it, "
     "(6) a side view of a clear vinyl umbrella, pale sky blue see-through with white shine marks and a few raindrops, and a wooden J handle"),
    # 묶음 12: 읽기 약했던 칸 재시도(music_box·shooting_star·dice·little_ghost). 기본 채택에는 안 들어가고 params.json 'cell' 로만 채택
    (["music_box", "shooting_star", "shooting_star_b", "dice", "dice_b", "little_ghost"], 8212,
     "top row from left to right: (1) a pink and gold jewelry style music box with a hinged open lid and a tiny ballerina inside, front view, "
     "(2) a bright yellow five-pointed star with small motion lines trailing to its upper right, (3) a large yellow five-pointed star with a smiling face and a blue comet tail behind it; "
     "bottom row from left to right: (4) a red six-sided dice cube with white pips showing three faces in an isometric view, "
     "(5) a white dice cube with black pips and a dark outline on each face edge, isometric view, (6) a cute little white ghost with a dark blue outline, two black dot eyes, pink cheeks and a smiling mouth"),
]
SAMPLES = {k: i for i, k in enumerate(["bungeoppang", "tangerine", "snowman", "raincoat", "coffee", "clover"])}  # raw_a_try1 칸
P1 = ["bungeoppang", "sweet_potato", "hand_warmer", "tangerine", "hoppang", "snowman", "mittens", "hot_cocoa", "hotteok", "fishcake",
      "raincoat", "rain_boots", "clear_umbrella", "rainbow", "snowflake", "rubber_duck",
      "coffee", "paw_print", "clover", "balloon", "konpeito", "tiny_pot", "lucky_coin", "paper_plane"]
P2 = ["kitten", "puppy", "hamster", "chick", "bunny", "penguin", "teddy_bear", "goldfish_bowl", "hedgehog", "frog", "ladybug", "butterfly",
      "strawberry", "cupcake", "donut", "kimbap", "tteokbokki", "ice_cream", "macaron", "pudding", "dalgona", "strawberry_milk", "candy", "cherry"]
P3 = ["music_box", "snow_globe", "love_letter", "crown", "ribbon", "gem", "magic_wand", "hourglass", "old_key", "bell", "crystal_ball", "mushroom",
      "cactus", "sunflower", "moon", "shooting_star", "cloud_buddy", "sun_face", "little_ghost", "lantern", "rocket", "dice", "paper_crane", "kite"]
PAGES = [P1, P2, P3]
KEYS = P1 + P2 + P3
LABEL = dict(zip(P1, "붕어빵 군고구마 손난로 귤 호빵 눈사람 털장갑 핫초코 호떡 어묵꼬치 노란우비 장화 투명우산 무지개 눈결정 오리 커피 발도장 네잎클로버 풍선 별사탕 작은화분 행운동전 종이비행기".split()))
LABEL.update(zip(P2, "아기고양이 강아지 햄스터 병아리 토끼 펭귄 곰인형 금붕어 고슴도치 개구리 무당벌레 나비 딸기 컵케이크 도넛 김밥 떡볶이 아이스크림 마카롱 푸딩 달고나 딸기우유 사탕 체리".split()))
LABEL.update(zip(P3, "오르골 스노우볼 연애편지 왕관 리본 보석 마법봉 모래시계 낡은열쇠 종 수정구슬 버섯 선인장 해바라기 달 별똥별 구름이 해님 꼬마유령 등불 로켓 주사위 종이학 연".split()))
CANDS = {k: i for i, k in enumerate(BATCHES[11][0])}  # 다시 그리기 후보 칸


def balance_used():
    m = json.loads((OUT / "params.json").read_text())
    return sum(c["cost"] for c in m["calls"] if c["batch"] >= T82_FROM)


def gen(i, seed=None):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"balance_start": balance(), "cap": CAP, "calls": []}
    if i >= T82_FROM and "t82_balance_start" not in m:
        m["t82_balance_start"], m["t82_cap"] = balance(), CAP
    used = sum(c["cost"] for c in m["calls"] if c["batch"] >= T82_FROM) if i >= T82_FROM else sum(c["cost"] for c in m["calls"] if c["batch"] < T82_FROM)
    cap = CAP if i >= T82_FROM else 50
    est = m["calls"][-1]["cost"] if m["calls"] else EST
    if used + est > cap:
        raise SystemExit(f"누적 상한 {cap} 초과 예상(지금 {used} + 약 {est}) — 중단")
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
    m["calls"].append({"batch": i, "try": k, "seed": seed, "keys": keys, "endpoint": "/v2/create-image-pro-flash", "request": req, "status": r.get("status"),
                       "balance_before": before, "balance_after": after, "cost": before - after if before - after > 0 else est})
    if i >= T82_FROM:
        m["t82_balance_end"] = after
    else:
        m["balance_end"] = after
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"batch{i} try{k}: {r.get('status')} 잔액 {before} -> {after} png={'ok' if b64 else 'none'}")


def pick():
    """키 -> (raw 파일, 칸 번호). 묶음별 채택 시도는 params.json 의 'use'(없으면 try1), 칸 단위 지정은 'cell'({키: [묶음, 시도, 칸]}),
    다시 그리기 채택은 'redraw'({키: 후보 이름})."""
    m = json.loads((OUT / "params.json").read_text())
    use, cell, redraw = m.get("use", {}), m.get("cell", {}), m.get("redraw", {})
    res = {k: (CAND / "raw_a_try1.png", i) for k, i in SAMPLES.items()}
    for b, (keys, _, _) in enumerate(BATCHES[:12]):
        f = OUT / f"raw_b{b}_try{use.get(str(b), 1)}.png"
        for i, k in enumerate(keys):
            res[k] = (f, i)
    for k, (b, t, i) in cell.items():
        res[k] = (OUT / f"raw_b{b}_try{t}.png", i)
    for k, cand in redraw.items():
        res[k] = (OUT / f"raw_b11_try{use.get('11', 1)}.png", CANDS[cand])
    return res


def sprite(f, i):
    from PIL import Image
    cell = Image.open(f).convert("RGBA").crop(((i % 3) * 32, (i // 3) * 32, (i % 3) * 32 + 32, (i // 3) * 32 + 32))
    im = fit16(cell)
    bot = im.getchannel("A").getbbox()[3]
    if bot < 16:  # 아래쪽 기준선(16행 끝)에 맞춤
        im = im.transform((16, 16), Image.AFFINE, (1, 0, 0, 0, 1, -(16 - bot)), Image.NEAREST)
    return im


def build():
    from PIL import Image, ImageDraw, ImageFont
    DEST.mkdir(parents=True, exist_ok=True)
    src = pick()
    imgs = {k: sprite(*src[k]) for k in KEYS}
    for k in KEYS:
        imgs[k].save(DEST / f"{k}.png")
    font = ImageFont.truetype("/System/Library/Fonts/AppleSDGothicNeo.ttc", 12)
    ch = Image.open(CHAR / "m_0.png").convert("RGBA").crop((0, 0, 16, 32))

    def page(name, keys, labels, title):
        cw, rows = 100, (len(keys) + 5) // 6
        sh = Image.new("RGBA", (6 * cw + 20, rows * 100 + 30), (245, 245, 245, 255))
        d = ImageDraw.Draw(sh)
        d.text((10, 6), title, fill=(40, 40, 40), font=font)
        y = 26
        for r in range(rows):
            for c in range(6):
                if r * 6 + c >= len(keys):
                    break
                k = keys[r * 6 + c]
                x = 10 + c * cw
                bg = Image.new("RGBA", (16, 16), (200, 200, 200, 255)); bg.alpha_composite(imgs[k])
                sh.paste(bg, (x, y)); sh.paste(bg.resize((64, 64), Image.NEAREST), (x + 20, y))
                d.text((x, y + 68), k, fill=(40, 40, 40), font=font)
                d.text((x, y + 82), labels[k], fill=(110, 110, 110), font=font)
            y += 100
        half = (len(keys) + 1) // 2
        out = Image.new("RGBA", (max(sh.width, 12 * 72 + 20), sh.height + 2 * 2 * 64 + 60 + 20), (245, 245, 245, 255))
        out.alpha_composite(sh, (0, 0))
        d = ImageDraw.Draw(out)
        yy = sh.height
        d.text((10, yy), "캐릭터 옆 미리보기(낮·밤, 2x)", fill=(40, 40, 40), font=font)
        yy += 20
        for night in (False, True):
            for h in range(2):
                for c in range(12):
                    if h * 12 + c >= len(keys):
                        break
                    t = floor(36, 32, night); t.alpha_composite(ch, (3, 0)); t.alpha_composite(imgs[keys[h * 12 + c]], (19, 2))
                    out.paste(t.resize((72, 64), Image.NEAREST), (10 + c * 72, yy))
                yy += 64
        out.convert("RGB").save(OUT / name)

    for n, keys in enumerate(PAGES, 1):
        page(f"sheet_p{n}.png", keys, LABEL, f"{n}쪽 ({len(keys)}칸) — 1x 와 4x")
    # 다시 그리기 후보 시트
    m = json.loads((OUT / "params.json").read_text())
    ck = [k for k in CANDS if (OUT / f"raw_b11_try{m.get('use', {}).get('11', 1)}.png").exists()]
    if ck:
        f = OUT / f"raw_b11_try{m.get('use', {}).get('11', 1)}.png"
        for k in ck:
            imgs[k] = sprite(f, CANDS[k])
        page("sheet_redraw.png", ck, {k: k for k in ck}, "손난로·투명우산 다시 그리기 후보")
    print("ok", len(KEYS))


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        gen(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif sys.argv[1] == "build":
        build()

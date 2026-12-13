#!/usr/bin/env python3
"""T79: 제보 보상 소품(ADR-165 C) 화풍 시안 생성기 (표준 라이브러리 + Pillow 후처리).
시안 6종(붕어빵·귤·눈사람·노란 우비·커피·네잎클로버)을 화풍별로 '한 장(96x64, 32px 칸 3x2)'에 모아 생성한다.
API: POST /v2/create-image-pro-flash -> GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_trinkets_pixellab.py balance
       python3 tools/build_trinkets_pixellab.py gen <안 이름> [시드]      (원본 raw_<안>_try<n>.png 저장)
호출 상한(누적 가드): params.json 의 호출별 실제 cost(잔액 감소) 합계, 아직 모르면 추정치가 CAP(25)을 넘게 되면 호출 직전에 중단한다.
시작·종료 잔액은 params.json 의 balance_start/balance_end 로 남긴다. 실제 브랜드·로고·글자는 넣지 않는다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "trinkets_candidates"
PROPS = ROOT / "client" / "public" / "assets" / "props"
API = "https://api.pixellab.ai/v2"
CAP = 25  # T79 시안 단계 누적 상한
EST = 9   # 실제 비용 확인 전 호출당 추정(첫 호출 뒤 실측으로 대체)
SIZE = (96, 64)  # 32px 칸 3x2
ORDER = ["bungeoppang", "tangerine", "snowman", "raincoat", "coffee", "clover"]
CELLS = ("six separate small items on a plain transparent background arranged in a grid of 3 columns and 2 rows, each item centered in its own 32x32 cell and only {px} pixels big (a tiny sprite, lots of empty margin around it), "
         "top row from left to right: (1) a fish-shaped bungeoppang pastry with a cute face-less fish tail and fins, golden brown, "
         "(2) a round orange tangerine with a small green leaf on top, "
         "(3) a tiny cute snowman with two stacked white snowballs, a red scarf and a carrot nose; "
         "bottom row from left to right: (4) a bright yellow raincoat with a hood and two buttons, "
         "(5) a takeaway paper coffee cup with a lid and a brown sleeve, no logo no text, "
         "(6) a four-leaf clover, green")
STYLES = {
    # A 기존 날씨 소품과 같은 화풍(기존 props 를 스타일 이미지로 준다)
    "a": dict(px=16, seed=7901, ref=True, tail=("pixel art item icons, 16-bit game style, 1px black-ish dark outline, 3-4 tone shading with highlight and shadow, saturated colors, "
                                         "same style as the reference icons, no text, no logo, no real brand")),
    # B 더 둥글고 파스텔 치비풍
    "b": dict(px=13, seed=7902, ref=False, tail=("pixel art item icons, super cute kawaii chibi style, very round and plump soft shapes, soft pastel colors, 2-tone shading, "
                                          "1px dark colored outline (dark brown or dark navy, not pure black), tiny sparkle highlight, no text, no logo, no real brand")),
    # C 굵고 단순한 스티커풍(평면 색, 3색 이내)
    "c": dict(px=13, seed=7903, ref=False, tail=("pixel art item icons, bold sticker style, flat colors with no shading, very simple shapes, strong 1px black outline, "
                                          "only 3 or 4 flat colors per item, bright and cheerful, no text, no logo, no real brand")),
}


def key():
    k = os.environ.get("PIXEL_LAB_API_KEY")
    if not k and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text().splitlines():
            if line.startswith("PIXEL_LAB_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"\'')
    if not k:
        raise SystemExit("PIXEL_LAB_API_KEY 없음")
    return k


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, headers={
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-trinkets/1"},
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {path}: {e.read().decode()[:300]}")


def balance():
    return call("GET", "/balance")["subscription"]["generations"]


def find_b64(o):
    if isinstance(o, str):
        s = o.split(",", 1)[-1] if o.startswith("data:image") else o
        if s.startswith("iVBORw0KGgo"):
            return s
    elif isinstance(o, (dict, list)):
        for v in (o.values() if isinstance(o, dict) else o):
            r = find_b64(v)
            if r:
                return r
    return None


def style_ref():
    """기존 날씨 소품 6장을 96x64 시트(32px 칸 3x2, 칸 가운데 16x16)로 붙여 스타일 이미지로 쓴다."""
    from PIL import Image
    names = ["umbrella", "muffler", "gloves", "heavy_coat", "light_jacket", "mask_tissue"]
    sheet = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    for i, n in enumerate(names):
        sheet.alpha_composite(Image.open(PROPS / f"{n}.png").convert("RGBA"), ((i % 3) * 32 + 8, (i // 3) * 32 + 8))
    p = OUT / "style_ref_a.png"
    sheet.save(p)
    return p


def gen(name, seed_override=None):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"balance_start": balance(), "calls": []}
    st = STYLES[name]
    used = sum(c["cost"] for c in m["calls"])
    est = m["calls"][-1]["cost"] if m["calls"] else EST
    if used + est > CAP:
        raise SystemExit(f"누적 상한 {CAP}회 초과 예상(지금 {used} + 이번 약 {est}) — 중단")
    seed = seed_override if seed_override is not None else st["seed"]
    w, h = SIZE
    body = {"description": CELLS.replace("{px}", str(st["px"])) + ", " + st["tail"], "image_size": {"width": w, "height": h}, "seed": seed, "no_background": True}
    if st["ref"]:
        p = style_ref()
        body["style_image"] = {"image": {"type": "base64", "base64": base64.b64encode(p.read_bytes()).decode()},
                               "size": {"width": w, "height": h}, "usage_description": "same pixel art style, outline, shading and color feel of these icons"}
    before = balance()
    job = call("POST", "/create-image-pro-flash", body)
    jid = job["background_job_id"]
    for _ in range(75):
        time.sleep(4)
        r = call("GET", f"/background-jobs/{jid}")
        if r.get("status") in ("completed", "failed"):
            break
    after = balance()
    k = sum(1 for x in m["calls"] if x["style"] == name) + 1
    req = {kk: v for kk, v in body.items() if kk != "style_image"}
    if st["ref"]:
        req["style_image"] = "tools/third_party/trinkets_candidates/style_ref_a.png (기존 props 6장 시트)"
    b64 = find_b64(r.get("last_response")) if r.get("status") == "completed" else None
    if b64:
        (OUT / f"raw_{name}_try{k}.png").write_bytes(base64.b64decode(b64))
    m["calls"].append({"style": name, "try": k, "endpoint": "/v2/create-image-pro-flash", "request": req, "status": r.get("status"),
                       "balance_before": before, "balance_after": after, "cost": before - after if before - after > 0 else est})
    m["balance_end"] = after
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"{name} try{k}: {r.get('status')} 잔액 {before} -> {after} png={'ok' if b64 else 'none'}")


if __name__ == "__main__":
    if sys.argv[1] == "balance":
        print(balance())
    elif sys.argv[1] == "gen":
        gen(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)

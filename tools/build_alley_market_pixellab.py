#!/usr/bin/env python3
"""R11: alley_market(주택가 골목·시장) 후보용 PixelLab 생성기 (표준 라이브러리만).
API: POST /v2/create-image-pro-flash → GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_alley_market_pixellab.py balance
       python3 tools/build_alley_market_pixellab.py gen <이름> [시도 번호]
호출 상한: params.json의 호출별 추정 cost(외벽 6·오브젝트 5, 실패 포함) 합계가 CAP(40) 이상이면 호출 직전에 중단한다.
호출 전후 잔액 차이는 동시에 쓰는 다른 작업이 섞이므로 balance_diff_mixed로만 기록한다.
실제 브랜드·로고·상호는 넣지 않는다(일반 명사 간판만).
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "alley_market_candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 40
# 상한 판단용 추정 단가(과거 실측: 160x48 외벽 6회, 오브젝트 5회). 잔액 차이는 동시에 쓰는 다른 작업(T47)이 섞여 상한 판단에 못 쓴다.
EST_COST = {"facade": 6, "prop": 5}

TAIL = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, front view of a street-level building row seen straight on, "
        "the building fills the whole image from left wall to right wall and from roof line to ground line, flat roof line at the top, "
        "no sky, no background, no people, no cars, no real brand names or logos")
ITEMS = {
    # 외벽(160x48, 이어 붙이면 480x48)
    "facade_market": dict(size=(160, 48), style="bldg_c", seed=101, desc=(
        "traditional Korean street market shop row, three low one-story shops side by side under a long striped canvas awning (red-white and green-white), "
        "wooden crates of fruit and vegetables stacked in front, small plain signboards reading only generic words like 'fruit' and 'snack', "
        "tiled roof eaves, warm brick and plaster walls")),
    "facade_house": dict(size=(160, 48), style="bldg_c", seed=202, desc=(
        "old residential neighborhood two-story brick villa row house, pale red brick wall, small square windows with white frames, "
        "an air conditioner outdoor unit and a small balcony with laundry, green metal front door, flat concrete roof with a water tank")),
    "facade_hardware": dict(size=(160, 48), style="bldg_c", seed=303, desc=(
        "low two-story mixed shop building in a Korean backstreet, ground floor shops with glass fronts: a hardware store with tools and buckets outside, "
        "a laundromat, plain blue signboards reading only generic words like 'hardware', beige tiled wall, pipes on the wall, flat roof")),
    # 소품 (no_background)
    "prop_stall_fruit": dict(size=(48, 32), style="bus_stop", seed=404, nobg=True, desc=(
        "small market stall seen from the front: wooden table with crates of apples, oranges and green vegetables, "
        "a striped red-and-white canvas awning on two poles above, no text")),
    "prop_cart_snack": dict(size=(48, 32), style="bus_stop", seed=505, nobg=True, desc=(
        "Korean street snack food cart seen from the front: a small wheeled cart with a glass steam box showing skewers and rice cakes in red sauce, "
        "a blue-and-white canopy on top, a stack of paper cups, a gas tank below, no text")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-alley/1"},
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
    elif isinstance(o, dict):
        for v in o.values():
            r = find_b64(v)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find_b64(v)
            if r:
                return r
    return None


def gen(name, seed_override=None):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"calls": []}
    used = sum(c.get("cost", 0) for c in m["calls"])
    if used >= CAP:
        raise SystemExit(f"상한 {CAP}회 도달({used}회) — 중단")
    it = ITEMS[name]
    w, h = it["size"]
    seed = seed_override if seed_override is not None else it["seed"]
    style = CITY / (it["style"] + ".png")
    sw = int.from_bytes(style.read_bytes()[16:20], "big"); sh = int.from_bytes(style.read_bytes()[20:24], "big")
    body = {"description": it["desc"] + ", " + TAIL, "image_size": {"width": w, "height": h}, "seed": seed,
            "style_image": {"image": {"type": "base64", "base64": base64.b64encode(style.read_bytes()).decode()},
                            "size": {"width": sw, "height": sh},
                            "usage_description": "same pixel art style, outline thickness and color feel"}}
    if it.get("nobg"):
        body["no_background"] = True
    before = balance()
    job = call("POST", "/create-image-pro-flash", body)
    jid = job["background_job_id"]
    for _ in range(75):
        time.sleep(4)
        st = call("GET", f"/background-jobs/{jid}")
        if st.get("status") in ("completed", "failed"):
            break
    after = balance()
    usage = (st.get("last_response") or {}).get("usage") if isinstance(st.get("last_response"), dict) else None
    k = sum(1 for x in m["calls"] if x["name"] == name) + 1
    req = {kk: v for kk, v in body.items() if kk != "style_image"}
    req["style_image"] = f"tools/third_party/pixellab_city/{it['style']}.png ({sw}x{sh})"
    rec = {"name": name, "try": k, "endpoint": "/v2/create-image-pro-flash", "request": req, "status": st.get("status"),
           "usage": usage, "balance_before": before, "balance_after": after,
           "balance_diff_mixed": before - after,
           "cost": EST_COST["prop" if it.get("nobg") else "facade"]}
    b64 = find_b64(st.get("last_response")) if st.get("status") == "completed" else None
    if b64:
        (OUT / f"raw_{name}_try{k}.png").write_bytes(base64.b64decode(b64))
    m["calls"].append(rec)
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"{name} try{k}: {st.get('status')} 잔액 {before} → {after} usage={usage} png={'ok' if b64 else 'none'}")


if __name__ == "__main__":
    if sys.argv[1] == "balance":
        print(balance())
    elif sys.argv[1] == "gen":
        gen(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)

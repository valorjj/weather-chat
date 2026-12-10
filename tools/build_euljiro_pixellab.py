#!/usr/bin/env python3
"""T70: alley_market 을지로 변형(레트로 골목, ADR-147) 용 PixelLab 생성기 (표준 라이브러리만).
API: POST /v2/create-image-pro-flash → GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_euljiro_pixellab.py balance
       python3 tools/build_euljiro_pixellab.py gen <이름> [시드]
호출 상한(누적 가드): params.json 의 호출별 추정 cost(외벽 6·소품 5, 실패 포함) 합계에 이번 호출을 더해 CAP(40)을 넘으면 호출 직전에 중단한다.
호출 전후 잔액 차이는 동시에 쓰는 다른 작업이 섞이면 못 믿으니 balance_diff_mixed 로만 기록한다.
실제 상호·브랜드·로고는 넣지 않는다(업종 단어만).
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_euljiro"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 40  # T70 누적 상한(호출별 추정 cost 합계, 실패 포함)
EST_COST = {"facade": 6, "prop": 5}

TAIL = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, front view of a street-level building row seen straight on, "
        "the building fills the whole image from left wall to right wall and from roof line to ground line, flat roof line at the top, "
        "no sky, no background, no people, no cars, no real brand names or logos, no text, no letters")

ITEMS = {
    "facade_print": dict(size=(160, 48), style="bldg_c", seed=7001, desc=(
        "old three-story retro Korean printing-shop alley building in Euljiro Seoul, worn beige and mint square tile exterior walls, "
        "ground floor with a half-open gray corrugated steel roll-up shutter and a rusty metal door, stacks of paper reams inside, "
        "upper floors with small barred windows, air conditioner outdoor units and tangled black electric wires, faded paint")),
    "facade_tools": dict(size=(160, 48), style="bldg_c", seed=7002, desc=(
        "old two-story Korean hardware and industrial tool shop building in a retro Seoul backstreet, dark green steel shutters and a metal door, "
        "pegboard of wrenches and pipes visible, stained concrete and gray tile walls, rusty pipes, air conditioner units, tangled power cables")),
    "facade_light": dict(size=(160, 48), style="bldg_c", seed=7003, desc=(
        "old three-story Korean lighting shop building in a retro Seoul alley, ground floor glass window crowded with many hanging pendant lamps and glowing bulbs "
        "and chandeliers, warm yellow light, worn brick and tile walls above, tangled wires")),
    "prop_table": dict(size=(48, 32), style="bus_stop", seed=7004, nobg=True, desc=(
        "Korean alley street pub outdoor seating seen from the front: a small round red plastic table with a few green beer bottles and a snack plate, "
        "two red plastic stools in front of it, a stack of beer crates beside, no text")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-euljiro/1"},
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
    it = ITEMS[name]
    est = EST_COST["prop" if it.get("nobg") else "facade"]
    if used + est > CAP:
        raise SystemExit(f"누적 상한 {CAP}회 초과 예상(지금 {used}회 + 이번 {est}회) — 중단")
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

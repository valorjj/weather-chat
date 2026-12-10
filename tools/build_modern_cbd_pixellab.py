#!/usr/bin/env python3
"""T66: modern_cbd(세련된 도심 오피스 지구) 후보용 PixelLab 생성기 (표준 라이브러리만).
API: POST /v2/create-image-pro-flash -> GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_modern_cbd_pixellab.py balance
       python3 tools/build_modern_cbd_pixellab.py gen <이름> [시드]
호출 상한(누적 가드): params.json의 호출별 추정 cost(외벽 9·소품 5, 실패 포함) 합계가 CAP(100: 후보 25 + 본 제작 75)을 넘게 되면 호출 직전에 중단한다.
호출 전후 잔액 차이는 동시에 쓰는 다른 작업(T67 등)이 섞이므로 balance_diff_mixed로만 기록한다.
실제 회사명·건물명·로고·간판은 넣지 않는다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_modern_cbd" / "candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 100  # 템플릿 누적 상한(T66 후보 25 + T69 본 제작 75): 호출별 추정 cost(= 크레딧 '회', 실패 포함) 합계. 이번 호출로 넘으면 호출 전에 중단한다.
# T69 본 제작은 후보 원본(raw_*_try1)을 그대로 재사용해 추가 호출 0회(누적 23회). 건물을 더 뽑을 때만 gen 을 쓴다.
# 실측: 240x80 외벽 1장 9회(잔액 843 -> 834), 소품은 기존 템플릿 실측대로 5회로 센다.
EST_COST = {"facade": 9, "prop": 5}

TAIL_FACADE = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, seen straight from the front, "
               "buildings only, flat bottom edge at the ground line, transparent sky, no sky, no people, no cars, no real brand names, no logos, no text, no signage")
TAIL_PROP = "pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, front view, no people, no text, no logos"
ITEMS = {
    # A 판교형: 낮은 유리 사옥 + 넓은 데크
    "facade_a_l": dict(size=(240, 80), style="bldg_c", seed=2101, kind="facade", nobg=True, desc=(
        "a row of low and mid-rise modern glass office buildings of a tech campus, 4 to 7 floors, blue-green glass curtain wall with white horizontal floor bands, "
        "a long ground-floor glass lobby, a roof garden terrace, light gray concrete frames, flat bottom edge")),
    "facade_a_r": dict(size=(240, 80), style="bldg_c", seed=2102, kind="facade", nobg=True, desc=(
        "a row of low and mid-rise modern glass office buildings of a tech campus, 4 to 7 floors, silver and teal glass curtain wall, stepped terraces with small trees, "
        "a glass skybridge between two blocks, a long ground-floor glass lobby, flat bottom edge")),
    # B 강남·여의도형: 초고층
    "facade_b_l": dict(size=(240, 80), style="bldg_c", seed=2201, kind="facade", nobg=True, desc=(
        "two very tall glass skyscrapers filling the whole canvas height and continuing past the top edge, dense blue glass curtain wall grid with thin steel mullions, "
        "sky reflection on the glass, a wide stone podium base with a glass lobby, flat bottom edge")),
    "facade_b_r": dict(size=(240, 80), style="bldg_c", seed=2202, kind="facade", nobg=True, desc=(
        "two very tall glass skyscrapers of different widths filling the whole canvas height and continuing past the top edge, dark steel-blue glass curtain wall, "
        "vertical fins, a stone podium base with a glass lobby, flat bottom edge")),
    # C 가산·구로형: 지식산업센터 박스형
    "facade_c_l": dict(size=(240, 80), style="bldg_c", seed=2301, kind="facade", nobg=True, desc=(
        "two boxy mid-rise vocational office and light-industry towers, 10 to 12 floors, gray precast concrete panels with rows of small square ribbon windows, "
        "a blue accent band and an exterior stair tower with a loading dock at the ground floor, flat bottom edge")),
    "facade_c_r": dict(size=(240, 80), style="bldg_c", seed=2302, kind="facade", nobg=True, desc=(
        "three boxy mid-rise office-factory blocks side by side, 9 to 12 floors, beige and gray panel walls with rows of small windows, a glass entrance canopy, "
        "rooftop air conditioning units, flat bottom edge")),
    # 소품
    "prop_sculpture": dict(size=(48, 64), style="bus_stop", seed=2401, kind="prop", nobg=True, desc=(
        "an abstract modern public sculpture on a low stone base in a city plaza: interlocking polished stainless steel rings and a curved ribbon form, "
        "bright silver with blue reflections, seen from the front, fills the whole canvas, no real artwork")),
    "prop_pubbike": dict(size=(32, 24), style="bus_stop", seed=2402, kind="prop", nobg=True, desc=(
        "a short row of three identical plain public rental bicycles parked in a docking rack, seen from the front-side, mint green frames, gray rack, "
        "no logos, fills the whole canvas")),
    "prop_kiosk": dict(size=(32, 40), style="bus_stop", seed=2403, kind="prop", nobg=True, desc=(
        "a small modern city information kiosk booth seen from the front: a slim white and gray metal booth with a glass window, a touch screen panel "
        "and a small awning, no text, no logos, fills the whole canvas")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-modern-cbd/1"},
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
    it = ITEMS[name]
    used = sum(c.get("cost", 0) for c in m["calls"])
    if used + EST_COST[it["kind"]] > CAP:
        raise SystemExit(f"누적 상한 {CAP}회 초과 예상(지금 {used}회 + 이번 {EST_COST[it['kind']]}회) — 중단")
    w, h = it["size"]
    seed = seed_override if seed_override is not None else it["seed"]
    style = CITY / (it["style"] + ".png")
    sw = int.from_bytes(style.read_bytes()[16:20], "big"); sh = int.from_bytes(style.read_bytes()[20:24], "big")
    body = {"description": it["desc"] + ", " + (TAIL_FACADE if it["kind"] == "facade" else TAIL_PROP), "image_size": {"width": w, "height": h}, "seed": seed,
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
           "cost": EST_COST[it["kind"]]}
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

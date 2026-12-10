#!/usr/bin/env python3
"""R16: 역 전용 꾸밈(ADR-118) 후보용 PixelLab 생성기 (표준 라이브러리만). R11 `build_alley_market_pixellab.py`와 같은 방식.
API: POST /v2/create-image-pro-flash → GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_station_pixellab.py balance
       python3 tools/build_station_pixellab.py gen <이름> [시드]
호출 상한: params.json의 호출별 추정 cost(오브젝트 5, 실패 포함) 합계가 CAP(30) 이상이면 호출 직전에 중단한다. (호출 수는 params.json의 calls 길이를 직접 센다.)
호출 전후 잔액 차이는 동시에 쓰는 다른 작업이 섞일 수 있어 balance_diff_mixed로만 기록한다.
코드로 그릴 수 있는 것은 코드로 그린다(build_station_candidates.py). 여기서는 출구 캐노피·승차권 판매기만 '대안 후보'로 만든다.
실제 운영사 로고·브랜드·글자는 넣지 않는다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "station_candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 30
# 상한 판단용 추정 단가(과거 실측: 오브젝트 5회). 잔액 차이는 다른 작업이 섞일 수 있어 상한 판단에 못 쓴다.

TAIL = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, front view seen straight on, "
        "no background, no people, no text, no letters, no real brand names or logos")
EST_COST = {"prop": 5}
ITEMS = {
    "exit_canopy": dict(size=(48, 48), style="bus_stop", seed=1601, desc=(
        "subway station entrance with a glass canopy roof on a steel frame over a staircase going down underground, "
        "glass side panels, dark stairwell with handrails and descending steps, a yellow tactile paving strip on the ground in front, "
        "an empty blank rectangular sign space on top of the roof")),
    "ticket_machine": dict(size=(16, 32), style="vending", seed=1602, desc=(
        "subway ticket vending machine seen from the front: slim blue body, a small display screen at the top, a keypad, "
        "a card and bill slot, a ticket output tray at the bottom")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-station/1"},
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
           "cost": EST_COST["prop"]}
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

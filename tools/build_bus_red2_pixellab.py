#!/usr/bin/env python3
"""PixelLab로 2층 빨간 광역버스(96x48, 옆모습, 투명 배경) 후보를 만든다 (ADR-098, 표준 라이브러리만).
API: POST /v2/create-image-pro-flash (style_image = 기존 파랑 버스) → GET /v2/background-jobs/{id} 폴링.
키는 환경변수 PIXEL_LAB_API_KEY 또는 루트 .env에서 읽고 출력하지 않는다. 실제 회사 로고·노선 번호·글자는 넣지 않는다.
실행:  python3 tools/build_bus_red2_pixellab.py balance
       python3 tools/build_bus_red2_pixellab.py generate <번호>     (호출 상한 가드: params.json의 합계가 30회를 넘으면 중단)
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_city" / "bus_red2_candidates"
STYLE = ROOT / "tools" / "third_party" / "pixellab_city" / "bus_blue.png"
API = "https://api.pixellab.ai/v2"
CAP = 30
COMMON = ("pixel art side view of a red double-decker intercity commuter bus driving to the right, two full passenger decks "
          "with rows of windows on both decks, the entire body painted solid vivid red (#d62828) from roof to skirt, not white, light gray roof, dark tires, front headlights, "
          "empty blank destination display with no text, no logo, no letters, no numbers, black outline, flat colors, transparent background")
CANDS = {
    1: dict(extra="vivid red all over, tall boxy body, dark window glass", seed=11),
    2: dict(extra="deep crimson red body, wider windows, slightly rounded corners", seed=22),
    3: dict(extra="bright red with dark gray lower skirt, large front windshield on the upper deck", seed=33),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-bus/1"},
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


def generate(n):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"calls": []}
    used = sum(c.get("cost", 0) for c in m["calls"])
    if used >= CAP:
        raise SystemExit(f"상한 {CAP}회 도달({used}회) — 중단")
    c = CANDS[n]
    body = {"description": COMMON + ", " + c["extra"], "image_size": {"width": 96, "height": 48}, "no_background": True, "seed": c["seed"],
            "style_image": {"image": {"type": "base64", "base64": base64.b64encode(STYLE.read_bytes()).decode()},
                            "size": {"width": 96, "height": 32},
                            "usage_description": "same pixel art style, outline and palette feel; a city bus side view"}}
    before = balance()
    job = call("POST", "/create-image-pro-flash", body)
    jid = job["background_job_id"]
    for _ in range(60):
        time.sleep(4)
        st = call("GET", f"/background-jobs/{jid}")
        if st.get("status") in ("completed", "failed"):
            break
    after = balance()
    if st.get("status") != "completed":
        raise SystemExit(f"후보 {n} 실패: {str(st)[:300]}")
    b64 = find_b64(st.get("last_response"))
    if not b64:
        raise SystemExit("PNG 없음")
    k = sum(1 for x in m["calls"] if x["candidate"] == n) + 1
    (OUT / f"candidate_{n}_try{k}.png").write_bytes(base64.b64decode(b64))
    req = {kk: v for kk, v in body.items() if kk != "style_image"}
    req["style_image"] = "tools/third_party/pixellab_city/bus_blue.png (96x32)"
    m["calls"].append({"candidate": n, "try": k, "endpoint": "/v2/create-image-pro-flash", "request": req,
                       "balance_before": before, "balance_after": after, "cost": before - after})
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"후보 {n} 저장 (잔액 {before} → {after}, {before - after}회)")


if __name__ == "__main__":
    if sys.argv[1] == "balance":
        print(balance())
    elif sys.argv[1] == "generate":
        generate(int(sys.argv[2]))

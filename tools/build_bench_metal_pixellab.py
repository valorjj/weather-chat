#!/usr/bin/env python3
"""PixelLab로 도심형 쇠 벤치(64x16, 정면, 투명 배경) 후보를 만들고 다듬는다 (ADR-133, 표준 라이브러리만).
API: POST /v2/create-image-pro-flash (style_image = 기존 나무 벤치 `bench_long.png`, 크기·정면 구도만 따라 하고 재질·색은 쇠로) → GET /v2/background-jobs/{id} 폴링.
키는 환경변수 PIXEL_LAB_API_KEY 또는 루트 .env에서 읽고 출력하지 않는다. 실제 브랜드·로고·글자는 넣지 않는다.
실행:  python3 tools/build_bench_metal_pixellab.py balance
       python3 tools/build_bench_metal_pixellab.py generate <번호>   (호출 상한 가드: params.json의 비용 합계가 CAP(30)에 닿으면 중단)
채택: 후보 2(타공판 좌판)를 후처리 없이 pixellab_city/bench_metal.png로 복사했다(64x16, 알파 0/255, 바닥 y14로 나무 벤치와 같은 윤곽 상자). build_pixellab_tiles.py가 decor/bench_metal.png로 복사한다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_city" / "bench_metal_candidates"
STYLE = ROOT / "tools" / "third_party" / "pixellab_city" / "bench_long.png"
API = "https://api.pixellab.ai/v2"
CAP = 30  # 사용자 지정 상한: 이 작업에서 쓰는 PixelLab 사용량(잔액 감소 합계)
COMMON = ("pixel art, front view seen straight on of a long modern city street bench made of metal, four seats wide: "
          "dark charcoal gray steel frame with two sturdy end legs, seat and backrest made of thin horizontal silver steel slats, "
          "two armrests at both ends and one middle armrest divider, no wood, no brown, cool gray and silver colors only, "
          "black-ish dark outline, flat colors, no people, no text, no logo, transparent background")
CANDS = {
    1: dict(extra="slim steel slats, thin dark legs", seed=301),
    2: dict(extra="perforated metal plate seat and backrest, dark gray frame", seed=302),
    3: dict(extra="industrial galvanized steel, slats with small gaps, flat armrests", seed=303),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-bench/1"},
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
    body = {"description": COMMON + ", " + c["extra"], "image_size": {"width": 64, "height": 16}, "no_background": True, "seed": c["seed"],
            "style_image": {"image": {"type": "base64", "base64": base64.b64encode(STYLE.read_bytes()).decode()},
                            "size": {"width": 64, "height": 16},
                            "usage_description": "same canvas size, front view composition and outline thickness only; the material and colors must be gray steel, not wood"}}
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
    req["style_image"] = "tools/third_party/pixellab_city/bench_long.png (64x16)"
    m["calls"].append({"candidate": n, "try": k, "endpoint": "/v2/create-image-pro-flash", "request": req,
                       "balance_before": before, "balance_after": after, "cost": before - after})
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"후보 {n} 저장 (잔액 {before} → {after}, {before - after}회, 누적 {used + before - after}회)")


if __name__ == "__main__":
    if sys.argv[1] == "balance":
        print(balance())
    elif sys.argv[1] == "generate":
        generate(int(sys.argv[2]))

#!/usr/bin/env python3
"""T72: office_floor(빌딩 사무실 내부, 초대 전용 사내 익명방) 후보용 PixelLab 생성기 (표준 라이브러리만).
용도: 사무실 통창 밖에 보일 도심 풍경 원본만 만든다(실내 가구·바닥은 build_office_floor_candidates.py 가 코드로 그림).
API: POST /v2/create-image-pro-flash -> GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_office_floor_pixellab.py balance
       python3 tools/build_office_floor_pixellab.py gen <이름> [시드]
호출 상한(누적 가드): params.json의 호출별 추정 cost(풍경 9, 실패 포함) 합계가 CAP(25, 후보 단계)을 넘게 되면 호출 직전에 중단한다.
호출 전후 잔액(시작·종료)은 params.json 의 balance_before/after 로 남긴다. 실제 회사명·로고·간판·글자는 넣지 않는다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_office_floor" / "candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 25  # T72 후보 단계 누적 상한: 호출별 추정 cost 합계(실패 포함). 이번 호출로 넘으면 호출 전에 중단한다.
# 실측: 240x80 1장 9회(잔액 843 -> 834).
EST_COST = {"view": 9}

TAIL_VIEW = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, seen straight from the front as a distant city view through an office window, "
             "no window frame, no sky gradient banding, no people, no cars, no real brand names, no logos, no text, no signage, fills the whole canvas edge to edge")
ITEMS = {
    # A 밝은 IT 오픈오피스 창밖: 맑은 낮 유리 사옥 도심
    "view_a": dict(size=(240, 80), style="bldg_c", seed=7201, kind="view", nobg=False, desc=(
        "a bright clear daytime skyline of a modern city seen from a high floor: many glass and steel skyscrapers of different heights in blue and teal, "
        "a wide river with a bridge and green riverside trees in the middle distance, light blue sky with a few white clouds at the top")),
    # B 전통 대기업 사무실 창밖: 빽빽한 회색 업무지구
    "view_b": dict(size=(240, 80), style="bldg_c", seed=7202, kind="view", nobg=False, desc=(
        "a daytime view of a dense old-fashioned downtown business district seen from a high floor: rows of gray concrete and beige stone office towers and mid-rise blocks, "
        "rooftop water tanks and antennas, a hazy pale sky with soft clouds, a hill with a few trees at the far back")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-office-floor/1"},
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
    body = {"description": it["desc"] + ", " + TAIL_VIEW, "image_size": {"width": w, "height": h}, "seed": seed,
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

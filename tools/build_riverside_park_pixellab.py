#!/usr/bin/env python3
"""R13: riverside_park(하천·공원 산책로) 후보용 PixelLab 생성기 (표준 라이브러리만).
API: POST /v2/create-image-pro-flash → GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_riverside_park_pixellab.py balance
       python3 tools/build_riverside_park_pixellab.py gen <이름> [시도 번호]
호출 상한: params.json의 호출별 추정 cost(외벽 6·오브젝트 5, 실패 포함) 합계가 CAP(40) 이상이면 호출 직전에 중단한다.
호출 전후 잔액 차이는 동시에 쓰는 다른 작업이 섞이므로 balance_diff_mixed로만 기록한다.
실제 브랜드·로고·상호는 넣지 않는다(일반 명사 간판만).
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "riverside_park_candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAP = 40  # R13 후보 호출 상한(round 표시가 없는 기록)
CAP_R14 = 60  # R14(정식 제작, 운동기구·정자 확대 재생성) 호출 상한: round == "R14" 기록만 센다
# 상한 판단용 추정 단가(실측: 240x48 원경 9회(far_towers_b 단독 구간), 48x32·64x48 오브젝트 5회). 잔액 차이는 동시에 쓰는 다른 작업(T47)이 섞여 상한 판단에 못 쓴다.
EST_COST = {"far": 9, "prop": 5, "prop_l": 7}  # prop_l: 64x48·80x64 큰 오브젝트(보수적으로 7로 센다)

TAIL_FAR = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, seen straight from the front, "
            "distant view, hazy muted colors, flat bottom edge, transparent sky, no sky, no people, no cars, no real brand names, no logos, no text")
TAIL_PROP = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, front view, no people, no text, no logos")
ITEMS = {
    # 원경(강 건너 스카이라인): 투명 하늘, 코드로 그린 하늘·능선 위에 얹는다
    "far_towers_a": dict(size=(240, 48), style="bldg_c", seed=1301, kind="far", nobg=True, desc=(
        "distant city skyline across a wide river seen from the bank: a row of tall apartment towers of different heights and a few glass office towers, "
        "muted blue-gray and beige colors with small lit window grids, a few low buildings at both ends")),
    "far_towers_b": dict(size=(240, 48), style="bldg_c", seed=1302, kind="far", nobg=True, desc=(
        "distant city skyline across a wide river seen from the bank: mid-rise apartment blocks and one slim tall tower, a hill with trees behind, "
        "muted blue-gray and beige colors with small window grids, a few low buildings at both ends")),
    # 공원 소품 (no_background)
    "prop_gym_walker": dict(size=(48, 32), style="bus_stop", seed=1401, kind="prop", nobg=True, desc=(
        "public outdoor fitness equipment in a Korean riverside park, seen from the front: a pair of metal waist-twister / air-walker machines "
        "on a small rubber mat, painted blue and yellow steel frames")),
    "prop_gym_bars": dict(size=(48, 32), style="bus_stop", seed=1402, kind="prop", nobg=True, desc=(
        "public outdoor fitness equipment in a Korean riverside park, seen from the front: a pull-up bar and parallel bars set, "
        "green and gray steel posts on a small rubber mat")),
    # R14: 나무(48x56)에 맞게 키운 재생성본(ADR-112). 같은 설명, 더 큰 캔버스
    "prop_gym_walker_l": dict(size=(64, 48), style="bus_stop", seed=1411, kind="prop_l", nobg=True, r14=True, desc=(
        "public outdoor fitness equipment in a Korean riverside park, seen from the front: a pair of tall metal waist-twister / air-walker machines "
        "on a rubber mat, painted blue and yellow steel frames, fills the whole canvas")),
    "prop_gym_bars_l": dict(size=(64, 48), style="bus_stop", seed=1412, kind="prop_l", nobg=True, r14=True, desc=(
        "public outdoor fitness equipment in a Korean riverside park, seen from the front: a tall pull-up bar and parallel bars set, "
        "green and gray steel posts on a rubber mat, fills the whole canvas")),
    "prop_pavilion_l": dict(size=(80, 64), style="bus_stop", seed=1413, kind="prop_l", nobg=True, r14=True, desc=(
        "Korean riverside park rest pavilion seen from the front: four wooden posts, a green tiled hip roof with upturned corners, a wooden bench platform under the roof, "
        "fills the whole canvas")),
    "prop_pavilion": dict(size=(64, 48), style="bus_stop", seed=1403, kind="prop", nobg=True, desc=(
        "small Korean riverside park rest pavilion seen from the front: four wooden posts, a green tiled hip roof, a wooden bench platform under the roof")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-riverside/1"},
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
    if it.get("r14"):
        used = sum(c.get("cost", 0) for c in m["calls"] if c.get("round") == "R14")
        if used >= CAP_R14:
            raise SystemExit(f"R14 상한 {CAP_R14}회 도달({used}회) — 중단")
    else:
        used = sum(c.get("cost", 0) for c in m["calls"] if c.get("round") != "R14")
        if used >= CAP:
            raise SystemExit(f"상한 {CAP}회 도달({used}회) — 중단")
    w, h = it["size"]
    seed = seed_override if seed_override is not None else it["seed"]
    style = CITY / (it["style"] + ".png")
    sw = int.from_bytes(style.read_bytes()[16:20], "big"); sh = int.from_bytes(style.read_bytes()[20:24], "big")
    body = {"description": it["desc"] + ", " + (TAIL_FAR if it["kind"] == "far" else TAIL_PROP), "image_size": {"width": w, "height": h}, "seed": seed,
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
    if it.get("r14"):
        rec["round"] = "R14"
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

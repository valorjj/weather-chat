#!/usr/bin/env python3
"""T67·T68: hanok_old_town(옛스러운 광화문·종로) PixelLab 생성기 (표준 라이브러리만). T67 = 후보, T68 = 본 제작(phase "final").
API: POST /v2/create-image-pro-flash -> GET /v2/background-jobs/{id} 폴링. 키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env(출력 안 함).
실행:  python3 tools/build_hanok_old_town_pixellab.py balance
       python3 tools/build_hanok_old_town_pixellab.py gen <이름> [시드]
누적 상한 가드(ADR-141): params.json의 호출별 추정 cost(실패 포함) 합계 + 이번 호출 추정 cost가 템플릿 총 상한 TOTAL_CAP(100)을 넘거나,
본 제작(phase "final") 합계가 FINAL_CAP(70)을 넘거나, 후보(phase 없음) 합계가 CAND_CAP(25)를 넘으면 호출 직전에 중단한다.
실제 건물·석상·문을 복제하지 않고, 상호·간판·로고·글자는 넣지 않는다.
"""
import base64, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_hanok_old_town" / "candidates"
CITY = ROOT / "tools" / "third_party" / "pixellab_city"
API = "https://api.pixellab.ai/v2"
CAND_CAP = 25  # 후보 단계 누적 상한(ADR-138 메인 기본값)
FINAL_CAP = 70  # 본 제작 누적 상한(T68, ADR-141)
TOTAL_CAP = 100  # 템플릿 전체(후보+본 제작) 상한(ADR-083·138)
EST_COST = {"far": 9, "prop": 5}  # 실측: 240x48 약 9, 64x48 이하 약 5


def est_cost(size):
    """그림 크기로 추정하는 호출 비용(보수적으로 올림). 실측: 64x48=5, 240x48=9 → 면적 기준 5 / 7 / 10."""
    a = size[0] * size[1]
    return 5 if a <= 4096 else 7 if a <= 8192 else 10

TAIL = ("pixel art, 16-bit style, black-ish dark outline, flat colors with light dithering, seen straight from the front, "
        "transparent background, flat bottom edge, no people, no real landmark replica, no real brand names, no logos, no text, no signs")
ITEMS = {
    # 전통 문 지붕 실루엣(위쪽 외벽 띠 위로 솟는다)
    "gate_roof": dict(size=(64, 48), style="bus_stop", seed=2101, kind="prop", desc=(
        "generic Korean traditional palace gate pavilion seen from the front: a two-tier dark gray tiled hip roof with gently upturned eaves, "
        "red-brown wooden pillars and a dark wooden double door under it, on a gray stone base, simple and small")),
    # 한옥 골목 지붕선(원경 띠)
    "hanok_row": dict(size=(240, 48), style="bldg_c", seed=2102, kind="far", desc=(
        "a row of Korean hanok traditional houses seen from the front in an old Seoul alley: dark gray tiled roofs with curved eaves, white plaster walls "
        "with wooden lattice windows and doors, low stone foundations, a couple of green pine trees behind, roofs of different heights")),
    # 청사초롱풍 가로등
    "lantern_post": dict(size=(48, 48), style="bus_stop", seed=2103, kind="prop", desc=(
        "a Korean traditional street lamp: a slim dark wooden post with a red and blue paper lantern (cheongsachorong style) hanging from a curved arm at the top, "
        "stone base, glowing warm paper")),
    # 해태풍 석상(특정 실제 석상 복제 아님)
    "haetae_statue": dict(size=(48, 48), style="bus_stop", seed=2104, kind="prop", desc=(
        "a generic Korean guardian beast stone statue sitting on a square stone pedestal, gray granite, simple chunky shape with a small horn and curly mane, "
        "not a copy of any real statue")),
    # ---- T68 본 제작 재생성(phase final) ----
    # 문 지붕: 64px 외벽 띠를 가득 채우도록 더 크게(T67 남은 이슈 1)
    "gate_roof_l": dict(size=(96, 64), style="bus_stop", seed=2201, kind="prop", phase="final", desc=(
        "generic Korean traditional palace gate pavilion seen from the front, large and tall: a two-tier dark gray tiled hip roof with gently upturned eaves "
        "filling the top of the image, red-brown wooden pillars and a dark wooden double door under it, on a gray stone base, wide and imposing, "
        "not a copy of any real gate")),
    # 한옥 지붕선 오른쪽 한 장: 왼쪽(hanok_row) 반전 재사용을 피한다(T67 남은 이슈 2)
    "hanok_row_r": dict(size=(240, 48), style="bldg_c", seed=2202, kind="far", phase="final", desc=(
        "a different row of Korean hanok traditional houses seen from the front in an old Seoul alley: dark gray tiled roofs with curved eaves, white plaster walls "
        "with wooden lattice windows and doors, low stone foundations, a large green pine tree on the right side, roofs of different heights, "
        "a taller two-story hanok building in the middle")),
    # 소나무: 코드로 그린 것이 가늘어서 교체(T67 남은 이슈 4)
    "pine_l": dict(size=(48, 64), style="bus_stop", seed=2203, kind="prop", phase="final", desc=(
        "a single Korean pine tree (sonamu) with a thick twisted reddish-brown trunk and a few layered flat dark green needle clouds on curved branches, "
        "full and lush, standing straight, no planter, no ground")),
    "pine_s": dict(size=(48, 48), style="bus_stop", seed=2204, kind="prop", phase="final", desc=(
        "a small Korean pine tree (sonamu) with a thick twisted reddish-brown trunk and two or three layered flat dark green needle clouds, "
        "bonsai-like garden pine, no planter, no ground")),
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-hanok/1"},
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
    w, h = it["size"]
    est, phase = est_cost((w, h)), it.get("phase", "cand")
    used = sum(c.get("cost", 0) for c in m["calls"])
    used_phase = sum(c.get("cost", 0) for c in m["calls"] if c.get("phase", "cand") == phase)
    cap = FINAL_CAP if phase == "final" else CAND_CAP
    if used + est > TOTAL_CAP or used_phase + est > cap:
        raise SystemExit(f"누적 상한 초과(전체 {used}+{est}/{TOTAL_CAP}, {phase} {used_phase}+{est}/{cap}) — 중단")
    seed = seed_override if seed_override is not None else it["seed"]
    style = CITY / (it["style"] + ".png")
    sw = int.from_bytes(style.read_bytes()[16:20], "big"); sh = int.from_bytes(style.read_bytes()[20:24], "big")
    body = {"description": it["desc"] + ", " + (TAIL), "image_size": {"width": w, "height": h}, "seed": seed,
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
           "cost": est, "phase": phase}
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

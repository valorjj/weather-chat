#!/usr/bin/env python3
"""T58: 비둘기·고양이 PixelLab 생성기 (표준 라이브러리만). `build_subway_platform_pixellab.py` 와 같은 방식.
키는 PIXEL_LAB_API_KEY 환경변수 또는 루트 .env (출력하지 않는다).
사용:  python3 tools/build_animals_pixellab.py balance
       python3 tools/build_animals_pixellab.py post <이름> <엔드포인트> <본문.json>   생성 호출 1회(작업 완료까지 기다림). 응답은 raw/ 에 저장
       python3 tools/build_animals_pixellab.py get <경로> [저장파일]                  GET(무료). 경로는 /characters/<id> 같은 것
       python3 tools/build_animals_pixellab.py fetch <url> <저장파일>                  결과 이미지 내려받기(무료)
상한: params.json 의 calls 길이(생성 호출 수)가 CAP(60) 이상이면 호출 직전에 중단한다.
호출 전후 잔액 차이(balance_diff_mixed)도 기록하지만 다른 작업이 섞일 수 있어 상한 판단에는 쓰지 않는다.
"""
import json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_animals"
API = "https://api.pixellab.ai/v2"
CAP = 60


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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-animals/1"},
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {path}: {e.read().decode()[:600]}")


def balance():
    return call("GET", "/balance")["subscription"]["generations"]


def post(name, endpoint, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "raw").mkdir(exist_ok=True)
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {"cap": CAP, "calls": []}
    if len(m["calls"]) >= CAP:
        raise SystemExit(f"상한 {CAP}회 도달({len(m['calls'])}회) — 중단")
    before = balance()
    job = call("POST", endpoint, body)
    jid = job.get("background_job_id")
    st = job
    if jid:
        for _ in range(120):
            time.sleep(5)
            st = call("GET", f"/background-jobs/{jid}")
            if st.get("status") in ("completed", "failed"):
                break
    after = balance()
    n = len(m["calls"]) + 1
    (OUT / "raw" / f"{n:02d}_{name}.json").write_text(json.dumps(st, ensure_ascii=False)[:2_000_000])
    rec = {"n": n, "name": name, "endpoint": "/v2" + endpoint, "request": {k: v for k, v in body.items() if "image" not in k},
           "status": st.get("status"), "balance_before": before, "balance_after": after, "balance_diff_mixed": before - after}
    m["calls"].append(rec)
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"[{n}/{CAP}] {name}: {st.get('status')} 잔액 {before} → {after}")
    print(json.dumps(st.get("last_response") or st, ensure_ascii=False)[:700])


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "balance":
        print(balance())
    elif c == "post":
        post(sys.argv[2], sys.argv[3], json.loads(Path(sys.argv[4]).read_text()))
    elif c == "get":
        r = call("GET", sys.argv[2])
        s = json.dumps(r, ensure_ascii=False, indent=1)
        if len(sys.argv) > 3:
            Path(sys.argv[3]).write_text(s)
        else:
            print(s[:6000])
    elif c == "pull":  # pull <character_id> <폴더>: 회전 4방향과 끝난 애니메이션 프레임을 내려받는다(무료). <폴더>/<애니메이션>/<방향>/<n>.png
        ch = call("GET", f"/characters/{sys.argv[2]}")
        dst = Path(sys.argv[3])
        def dl(u, f):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "weather-chat-animals/1"}), timeout=60).read())
        for d, u in (ch.get("rotation_urls") or {}).items():
            if u:
                dl(u, dst / "rotations" / f"{d}.png")
        for a in ch.get("animations", []):
            for dr in a["directions"]:
                for i, u in enumerate(dr["frames"]):
                    if u:
                        dl(u, dst / a["animation_type"] / dr["direction"] / f"{i}.png")
        print("pulled", [a["animation_type"] for a in ch.get("animations", [])])
    elif c == "fetch":
        req = urllib.request.Request(sys.argv[2], headers={"User-Agent": "weather-chat-animals/1"})
        Path(sys.argv[3]).write_bytes(urllib.request.urlopen(req, timeout=60).read())

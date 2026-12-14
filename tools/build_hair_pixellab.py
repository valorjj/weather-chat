#!/usr/bin/env python3
"""헤어스타일 후보(ADR-169-6, T85) PixelLab 호출 도구. 표준 라이브러리 + build_wardrobe_pixellab 재사용. 게임 코드·client/public/assets는 건드리지 않는다.

방식: 기본 몸(남 m / 여 f)의 대기 4방향(south·west·east·north) + 앉기(south) 5장을 PixelLab edit-animation-v2 한 번(10크레딧)으로
      '머리 모양만' 바꾸게 편집한다(스타일 하나 = 호출 1회). 걷기 프레임은 build_hair_candidates.py가 편집된 머리를 프레임별 머리 위치로 옮겨 만든다.
원본 응답·요청·실측 비용: tools/third_party/hair_candidates/<스타일 키>/ (raw/, params.json). API 키는 기록·출력하지 않는다.

실행:  python3 tools/build_hair_pixellab.py balance
       python3 tools/build_hair_pixellab.py gen <스타일 키> [--retry [--seed N]]   (원본이 있으면 호출 생략. --retry는 새 문구로 스타일당 1회만 재시도, 결과는 raw_retry1/)
       python3 tools/build_hair_pixellab.py status                         누적 청구·호출 수
"""
import base64
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_character_pixellab as B  # noqa: E402
import build_wardrobe_pixellab as W  # noqa: E402  (API 호출·키 읽기·원본 프레임 경로 재사용)

HAIR = ROOT / "tools" / "third_party" / "hair_candidates"
BUDGET_MAX = 180  # T85 누적 상한(실측 차감 합). 넘게 될 호출은 하지 않는다
MAX_CALLS_PER_STYLE = 2  # 첫 시도 + 재시도 1회

KEEP = "same thick dark outline, flat colors"
SAME = ("keep the same pose, face, eyes, skin, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, "
        "the hair color stays the same dark color, " + KEEP)
# kind: m 남 / f 여. FRONT는 앉기 프레임용 문구
STYLES = {
    "hair_buzz": dict(kind="m", seed=1, desc=(
        "a very short buzz cut sports haircut, the hair is cropped extremely close to the scalp as a thin dark cap with no bangs, "
        "the forehead is fully visible, replace only the hair, " + SAME)),
    "hair_side": dict(kind="m", seed=1, desc=(
        "a neat short side parted hairstyle, the hair is combed over to one side with a clear part line so that one side of the forehead is visible, "
        "short sides and back, replace only the hair, " + SAME)),
    "hair_curly": dict(kind="m", seed=1, desc=(
        "a fluffy curly perm hairstyle, the whole head of hair is puffed up into round bubbly curls, voluminous and rounded all around the head, "
        "replace only the hair, " + SAME)),
    "hair_pony": dict(kind="f", seed=1, desc=(
        "a ponytail hairstyle, the long hair is pulled back and tied in one single ponytail at the back of the head with a small hair tie, "
        "the tail hangs down behind the head and is visible from the side and from behind, front bangs stay, replace only the hair, " + SAME)),
    "hair_long": dict(kind="f", seed=1, desc=(
        "long straight hair that reaches all the way down the back to the waist, center parted bangs, straight smooth sleek hair falling behind the shoulders, "
        "replace only the hair, " + SAME)),
    "hair_bun": dict(kind="f", seed=1, desc=(
        "a round bun hairstyle, the hair is gathered and twisted up into one round ball shaped bun on top of the head, the rest of the hair is pulled up, "
        "no hair hanging down, replace only the hair, " + SAME)),
    "hair_hippie": dict(kind="f", seed=1, desc=(
        "a cute hippie perm hairstyle, very fluffy bouncy round curls all around the head like a poodle puppy, big puffy voluminous curly hair "
        "that frames the face and reaches the shoulders, replace only the hair, " + SAME)),
}
# 재시도(스타일당 1회)용 새 문구. 첫 결과가 스타일 특징을 못 살렸을 때만 쓴다
RETRY_DESC = {
    "hair_buzz": ("an extremely short military style buzz cut, the hair is shaved down to a very thin layer of stubble hugging the skull tightly, "
                  "the hairline is high so a wide bare forehead is clearly visible, absolutely no bangs and no fringe, small smooth round head silhouette, "
                  "replace only the hair, " + SAME),
    "hair_side": ("a classic side part hairstyle with a clearly visible thin part line on one side of the head, the hair is combed and swept sideways "
                  "across the top to the other side, the forehead is visible on the part side, short tapered sides, neat gentleman haircut, "
                  "replace only the hair, " + SAME),
    "hair_pony": ("a ponytail: all the hair is pulled back off the face and tied into one ponytail at the back of the head, the ponytail hangs straight down "
                  "close behind the neck and back and does not stick out sideways, seen from the side as a narrow tail along the back of the head, "
                  "seen from behind as a single tail hanging down the center of the back, no hair hanging at the sides of the face, replace only the hair, " + SAME),
}
FRONT = ", the character keeps facing the viewer with the face visible, front view, seated pose unchanged"
FRAMES = [("south", 0), ("west", 0), ("east", 0), ("north", 0), ("south", "sit")]


def raw_file(key, d, c):
    """채택한 원본. 재시도 결과를 쓰기로 했으면 스타일 폴더에 use_retry 파일을 둔다."""
    return HAIR / key / ("raw_retry1" if (HAIR / key / "use_retry").exists() else "raw") / f"{d}_{c}.png"


def meta_path(key):
    return HAIR / key / "params.json"


def meta_load(key):
    p = meta_path(key)
    return json.loads(p.read_text()) if p.exists() else {"key": key, "calls": []}


def total_charged():
    return sum(c.get("charged_generations", 0) for p in HAIR.glob("*/params.json") for c in json.loads(p.read_text())["calls"])


def padded_b64(path):
    """36x36 프레임을 44x44 캔버스 가운데에 얹어 보낸다(앉기 원본은 이미 44x44). 임시 파일 없이 메모리에서 만든다."""
    import io
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.size != (44, 44):
        canvas = Image.new("RGBA", (44, 44), (0, 0, 0, 0))
        canvas.paste(im, (W.PAD, W.PAD))
        im = canvas
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def gen(key, seed=None, retry=False):
    s = STYLES[key]
    kind = s["kind"]
    if all(raw_file(key, d, c).exists() for d, c in FRAMES) and not retry:
        print(f"{key}: 원본이 이미 있음 — 호출 생략")
        return
    m = meta_load(key)
    if len(m["calls"]) >= MAX_CALLS_PER_STYLE:
        raise SystemExit(f"{key}: 호출 {len(m['calls'])}회 이미 사용(스타일당 최대 {MAX_CALLS_PER_STYLE}회): 중단")
    if total_charged() + 10 > BUDGET_MAX:
        raise SystemExit(f"상한 {BUDGET_MAX}회 초과 예정(지금 {total_charged()}): 중단")
    sd = seed if seed is not None else s["seed"]
    desc = (RETRY_DESC[key] if retry else s["desc"]) + FRONT
    body = {"description": desc, "frames": [{"image": {"type": "base64", "base64": padded_b64(W.src_path(kind, d, c)), "format": "png"},
                                             "size": {"width": 44, "height": 44}} for d, c in FRAMES],
            "image_size": {"width": 44, "height": 44}, "no_background": True, "seed": sd}
    before = W.balance()
    job = W.call("POST", "/edit-animation-v2", body)
    jid = job["background_job_id"]
    st = {}
    for _ in range(90):
        time.sleep(5)
        st = W.call("GET", f"/background-jobs/{jid}")
        if st.get("status") in ("completed", "failed"):
            break
    after = W.balance()
    m["calls"].append({"endpoint": "/v2/edit-animation-v2", "status": st.get("status"), "seed": sd, "balance_before": before, "balance_after": after,
                       "charged_generations": before - after, "usage": (st.get("last_response") or {}).get("usage"),
                       "request": {k: v for k, v in body.items() if k != "frames"} | {"frames": [f"{kind}/{d}/{c}" for d, c in FRAMES], "pad_36_to_44": W.PAD}})
    (HAIR / key).mkdir(parents=True, exist_ok=True)
    meta_path(key).write_text(json.dumps(m, ensure_ascii=False, indent=1))
    if st.get("status") != "completed":
        raise SystemExit(f"{key} 실패: {str(st)[:400]}")
    outs = W.find_b64_list(st.get("last_response"), [])
    if len(outs) < len(FRAMES):
        raise SystemExit(f"{key}: 응답 이미지 {len(outs)}개 < 요청 {len(FRAMES)}개")
    rd = HAIR / key / ("raw" if len(m["calls"]) == 1 else f"raw_retry{len(m['calls']) - 1}")
    rd.mkdir(parents=True, exist_ok=True)
    for (d, c), b in zip(FRAMES, outs[-len(FRAMES):]):
        (rd / f"{d}_{c}.png").write_bytes(base64.b64decode(b))
    print(f"{key}: 완료, 청구 {before - after}회 (잔여 {after}), 누적 {total_charged()}회")


def main():
    a = sys.argv[1:]
    if a[:1] == ["balance"]:
        print(W.balance())
    elif a[:1] == ["status"]:
        print("누적 청구", total_charged(), "/", BUDGET_MAX)
        for k in STYLES:
            print(k, len(meta_load(k)["calls"]), "호출")
    elif a[:1] == ["gen"] and len(a) >= 2 and a[1] in STYLES:
        seed = int(a[a.index("--seed") + 1]) if "--seed" in a else None
        gen(a[1], seed, retry="--retry" in a)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

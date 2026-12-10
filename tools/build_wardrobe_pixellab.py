#!/usr/bin/env python3
"""꾸미기 옷(ADR-073) 제작 도구: PixelLab 편집 호출(gen) → 겹침 레이어 시트(build) → 확인 시트(preview). 표준 라이브러리만.

원리: 기존 남·여 기본 캐릭터 프레임(36x36 걷기·대기, 44x44 앉기)을 PixelLab edit-animation-v2로 '옷만' 바꾸게 편집하고,
      build_character_pixellab.py와 똑같은 창 자르기·알파 정리(16x32)를 거쳐 옷 픽셀만 투명 레이어로 떼어 낸다.
      레이어는 (a) 부위 구역 마스크 안의 편집 픽셀 전체 + 달라진 픽셀(상의·하의, '방식 B') 또는 (b) 새 물건 색 키(모자·가방)로 고른다.
      모자는 '하이브리드': 남자 몸 대기 4방향 + 앉기 1호출만 편집하고, 레이어를 프레임마다 머리 꼭대기 위치로 옮겨 남·여 모두에 얹는다.
옷 정의: 아래 CLOTHES 표 하나. 원본 응답·요청 파라미터·실측 비용: tools/third_party/pixellab_wardrobe/<키>/ (raw/, params.json; API 키는 기록하지 않음).
출력: client/public/assets/wardrobe/{top|bottom|hat|bag}/{키}_{m|f}.png (112x128, 캐릭터 시트와 같은 배치, 레이어 픽셀만)
      + {키}_{m|f}_sit.png (16x32, 앉은 캐릭터 characters/*_sit.png와 같은 좌표계)

실행:  python3 tools/build_wardrobe_pixellab.py balance            잔여 생성 횟수 조회(차감 없음)
       python3 tools/build_wardrobe_pixellab.py gen <키> [호출묶음] [--seed N]  PixelLab 호출(이미 원본이 있는 묶음은 다시 부르지 않음, --seed로 새 시드 재시도)
       python3 tools/build_wardrobe_pixellab.py build [--out 폴더] [키...]  원본 → 레이어 시트(결정적, 크레딧 0). 키를 주지 않으면 전부
       python3 tools/build_wardrobe_pixellab.py preview             확인 시트·GIF를 tools/third_party/pixellab_wardrobe/preview/ 에 만든다(크레딧 0)
"""
import base64
import colorsys
import json
import os
import struct
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_character_pixellab as B  # noqa: E402  (같은 창·알파 정리·재채색 규칙 재사용)

WARD = ROOT / "tools" / "third_party" / "pixellab_wardrobe"
PREVIEW = WARD / "preview"
OUT_ROOT = ROOT / "client" / "public" / "assets" / "wardrobe"
API = "https://api.pixellab.ai/v2"
BUDGET_MAX = 630  # 누적 상한(실측 차감 합). 첫 묶음 90 + T47 상한 480 + T48 마무리 4종 상한 90 + T62 겨울 한정 모자 2종 상한 40(니트는 코드 재채색, 호출 0). 초과 예정이면 호출하지 않는다
PAD = 4  # 36x36 프레임을 44x44 캔버스 가운데에 얹어 앉기(44x44)와 한 호출에 보낸다
DIRS = B.DIRS
W, H = B.FRAME_W, B.FRAME_H
COLS = B.COLS


# ---------------------------------------------------------------- 옷 정의 표
# part: top|bottom|hat|bag. kinds: 시트를 내는 성별. method: edit(성별별 편집)·hybrid(남자 대기 4방향+앉기 편집 → 위치 옮김)
# desc: PixelLab 편집 문구. key_hue: (색상 시작, 끝, 최소 채도, 최소 밝기) — 물건 색 키(모자·가방)
KEEP = "same thick dark outline, flat colors"
FRONT = ", the character keeps facing the viewer with the face visible, front view, seated pose unchanged"
CLOTHES = {
    "top_padding": dict(
        part="top", kinds=("m", "f"), method="edit", seed=1, sit=True, ext_hue=(60, 130, 0.2, 0.08),
        desc=("a long olive green puffer coat with horizontal quilted bands that reaches down to the knees, worn over the white shirt, "
              "replace the mustard yellow jacket and cover the upper part of the jeans or legs down to the knees, "
              "keep the same pose, head, face, hair, hands and shoes exactly the same, " + KEEP)),
    "bottom_jogger": dict(
        part="bottom", kinds=("m", "f"), method="edit", seed=1, sit=True, drop_jacket={"m": False, "f": True},
        desc=("black jogger sweatpants tapered tight at the ankles, replace only the navy blue jeans, "
              "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt and shoes exactly the same, " + KEEP)),
    "bag_briefcase": dict(
        part="bag", kinds=("m", "f"), method="edit", seed=1, sit=True, key_hue=(0, 40, 0.25, 0.06, 0.62),
        desc=("a dark brown leather briefcase carried by its handle in one hand at the side, add only the briefcase, "
              "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, " + KEEP)),
    "hat_beanie": dict(
        part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(340, 15, 0.45, 0.2),
        desc=("a plain red knit beanie hat pulled over the top of the head covering the top of the hair, add only the beanie, "
              "keep the same pose, face, hair below the beanie, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, " + KEEP)),
}
def pick(v, kind):
    """성별별로 다른 값(dict {m:…, f:…})이면 그 성별 값, 아니면 그대로."""
    return v[kind] if isinstance(v, dict) else v


OUT_SUB = {"top": "top", "bottom": "bottom", "hat": "hat", "bag": "bag"}


SAME_TOP = "keep the same pose, head, face, hair, hands, jeans and shoes exactly the same, " + KEEP
SAME_BOT = "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt and shoes exactly the same, " + KEEP
SAME_HAT = ("keep the same pose, face, hair below the hat, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, " + KEEP)
SAME_BAG = ("keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, " + KEEP)
CLOTHES.update({
    # ---- 상의(성별별 편집, 20회) ----
    "top_suit": dict(part="top", kinds=("m",), method="edit", seed=1, sit=True,
        desc="a dark navy blue suit jacket with a white dress shirt V neckline visible in the middle, replace the mustard yellow jacket, " + SAME_TOP),
    "top_blazer": dict(part="top", kinds=("f",), method="edit", seed=1, sit=True,
        desc="a short light pink blazer jacket ending at the waist with a white blouse V neckline visible, replace the mustard yellow jacket, " + SAME_TOP),
    "top_hoodie": dict(part="top", kinds=("m", "f"), method="edit", seed=1, sit=True,
        desc="a light gray pullover hoodie with the hood bunched behind the neck, replace the mustard yellow jacket, " + SAME_TOP),
    "top_track": dict(part="top", kinds=("m", "f"), method="edit", seed=1, sit=True,
        desc="a bright red zip-up track jacket with one thin white stripe along each sleeve, replace the mustard yellow jacket, " + SAME_TOP),
    "top_coat": dict(part="top", kinds=("m", "f"), method="edit", seed=1, sit=True,
        ext_hue={"m": (0, 360, 0.0, 0.18, 0.5, 0.2), "f": (28, 55, 0.15, 0.55, 1.0, 0.6)},
        desc={"m": "a long charcoal gray wool overcoat that reaches down to the knees, worn open over the white shirt, replace the mustard yellow jacket and cover the upper part of the jeans down to the knees, " + SAME_TOP,
              "f": "a long beige wool overcoat that reaches down to the knees, worn open over the white shirt, replace the mustard yellow jacket and cover the upper part of the jeans down to the knees, " + SAME_TOP}),
    "top_tshirt": dict(part="top", kinds=("m", "f"), method="edit", seed=1, sit=True,
        desc="a plain sky blue short sleeve t-shirt with bare skin colored arms, replace the mustard yellow jacket and the white shirt, " + SAME_TOP),
    # ---- 하의 ----
    "bottom_slacks": dict(part="bottom", kinds=("m", "f"), method="edit", seed=1, sit=True,
        desc="dark gray dress slacks with a straight cut, replace only the navy blue jeans, " + SAME_BOT),
    "bottom_jogger_f": None,
    "bottom_shorts": dict(part="bottom", kinds=("m",), method="edit", seed=1, sit=True,
        desc="khaki beige shorts that end above the knees with bare skin colored legs below them, replace only the navy blue jeans, " + SAME_BOT),
    "bottom_skirt": dict(part="bottom", kinds=("f",), method="edit", seed=1, sit=True, drop_jacket=True,
        desc="a knee length maroon red A-line skirt flaring out with bare skin colored legs below it, replace only the navy blue jeans, " + SAME_BOT),
    # ---- 모자(하이브리드, 10회) ----
    "hat_cap": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(205, 250, 0.45, 0.25),
        desc="a royal blue baseball cap with the brim pointing to the front of the head, add only the cap, " + SAME_HAT),
    "hat_bucket": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(70, 170, 0.2, 0.3),
        desc="a sage green bucket hat with a soft wide brim sloping down all around the head, add only the hat, " + SAME_HAT),
    "hat_earmuff": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(290, 350, 0.2, 0.4), min_frac=0.1,
        desc="pink fluffy earmuffs with a thin pink band over the top of the head and round pink ear covers on both sides, visible from every direction, add only the earmuffs, " + SAME_HAT),
    "hat_fedora": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=7, sit=True, key_hue=(0, 360, 0.0, 0.22, 0.62, 0.2),
        desc=("a dark charcoal gray felt fedora hat with a black ribbon band, the crown is pinched with a dent in the middle of the top, "
              "and a very narrow flat brim that sticks out only one pixel evenly all around, not wide, not curled, not a cowboy hat, add only the fedora, " + SAME_HAT)),
    "hat_trapper": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=7, sit=True,
        key_hue=((205, 255, 0.35, 0.18, 0.75), (35, 65, 0.0, 0.78, 1.0, 0.4)),
        desc=("a dark navy blue trapper hat with a thick bright cream white fur band along the front edge above the forehead, "
              "and two navy ear flaps with cream white fur lining hanging down over both ears, the hat body is navy blue and clearly different from the brown hair, add only the hat, " + SAME_HAT)),
    # ---- 가방 ----
    "bag_backpack": dict(part="bag", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(110, 175, 0.3, 0.12),
        desc="a forest green backpack worn on the back with two shoulder straps over the shoulders, big and clearly visible from behind and from the side, add only the backpack, " + SAME_BAG),
    "bag_cross": dict(part="bag", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(255, 310, 0.25, 0.2),
        desc="a small purple crossbody bag at the hip with a purple strap going diagonally across the chest, add only the bag, " + SAME_BAG),
    "bag_tote": dict(part="bag", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(30, 62, 0.08, 0.72, 1.0, 0.45),
        desc="a cream colored canvas tote bag hanging from one shoulder by two straps, the bag hangs long down at the side of the body, add only the tote bag, " + SAME_BAG),
    "bag_shopping": dict(part="bag", kinds=("m", "f"), method="edit", seed=1, sit=True, key_hue=(310, 350, 0.2, 0.5),
        desc=("a plain pink paper shopping bag with rope handles carried in one hand at the side, no text and no logo, add only the bag, " + SAME_BAG)),
})
del CLOTHES["bottom_jogger_f"]
# T62 겨울 니트 스웨터: PixelLab 호출 없이 운동복 집업(top_track) 레이어의 윤곽을 쓰고 색만 초록으로 바꿔 흰 줄무늬 띠를 칠한다(method="recolor", 호출 0)
CLOTHES["top_knit"] = dict(part="top", kinds=("m", "f"), method="recolor", sit=True, base="top_track", hue=138, stripes=(3, 5))
CLOTHES.update({
    # ---- T62 겨울 한정 모자(하이브리드, 10회씩). 니트 스웨터는 PixelLab 없이 top_track 레이어를 코드로 재채색(아래 build_knit) ----
    "hat_santa": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, clip_ok=40, shift_ok=16,
        key_hue=((340, 15, 0.45, 0.2), (0, 360, 0.0, 0.8, 1.0, 0.2)),
        desc=("a classic red Santa Claus hat with a thick bright white fluffy fur band along the bottom edge above the forehead "
              "and a small white pompom ball at the tip of the short cone, no text, no logo, add only the Santa hat, " + SAME_HAT)),
    "hat_reindeer": dict(part="hat", kinds=("m", "f"), method="hybrid", seed=1, sit=True, key_hue=(20, 50, 0.3, 0.45), clip_ok=40, shift_ok=8, tint=(26, 0.6, 0.62),
        desc=("a thin light tan headband over the top of the head with two small short light tan brown reindeer antlers sticking up from it, "
              "each antler with one small branch, the antlers are short, no red nose, the face is not covered at all, add only the headband and antlers, " + SAME_HAT)),
})


def call_groups(key):
    """호출 묶음 이름 → (kind, [(방향, 열)]). 열 0=대기, 1~6=걷기, 'sit'=앉기. 한 호출 최대 16장."""
    c = CLOTHES[key]
    if c["method"] == "hybrid":
        fr = [(d, 0) for d in DIRS]
        return {"m_h": ("m", fr + ([("south", "sit")] if c["sit"] else []))}
    out = {}
    for kind in c["kinds"]:
        out[f"{kind}_a"] = (kind, [("south", i) for i in range(7)] + [("east", i) for i in range(7)] + ([("south", "sit")] if c["sit"] else []))
        out[f"{kind}_b"] = (kind, [("west", i) for i in range(7)] + [("north", i) for i in range(7)])
    return out


# ---------------------------------------------------------------- API (키는 환경변수 또는 루트 .env에서 읽기만 하고 출력·저장하지 않는다)
def api_key():
    k = os.environ.get("PIXEL_LAB_API_KEY")
    if not k and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text().splitlines():
            if line.startswith("PIXEL_LAB_API_KEY="):
                k = line.split("=", 1)[1].strip().strip("\"'")
    if not k:
        raise SystemExit("PIXEL_LAB_API_KEY 없음")
    return k


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, headers={
        "Authorization": "Bearer " + api_key(), "Content-Type": "application/json", "User-Agent": "weather-chat-wardrobe/1"},
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {path}: {e.read().decode()[:400]}")


def balance():
    return call("GET", "/balance")["subscription"]["generations"]


def find_b64_list(o, out):
    if isinstance(o, str):
        s = o.split(",", 1)[-1] if o.startswith("data:image") else o
        if s.startswith("iVBORw0KGgo"):
            out.append(s)
    elif isinstance(o, dict):
        for v in o.values():
            find_b64_list(v, out)
    elif isinstance(o, list):
        for v in o:
            find_b64_list(v, out)
    return out


def src_path(kind, d, c):
    if c == "sit":
        return B.SIT_SRC / f"{kind}_sit_south.png"
    if c == 0:
        return B.SRCS[kind] / "rotations" / f"{d}.png"
    return B.SRCS[kind] / "animations" / "walking" / d / f"frame_{c - 1:03d}.png"


def padded_b64(path):
    w, h, rows = B.read_png(path)
    if w == 44:
        return base64.b64encode(path.read_bytes()).decode()
    out = [[(0, 0, 0, 0)] * 44 for _ in range(44)]
    for y in range(h):
        for x in range(w):
            out[y + PAD][x + PAD] = rows[y][x]
    tmp = WARD / "_pad_tmp.png"
    B.write_png(tmp, 44, 44, out)
    data = base64.b64encode(tmp.read_bytes()).decode()
    tmp.unlink()
    return data


def meta_path(key):
    return WARD / key / "params.json"


def meta_load(key):
    p = meta_path(key)
    return json.loads(p.read_text()) if p.exists() else {"key": key, "calls": []}


def total_charged():
    t = 0.0
    for p in WARD.glob("*/params.json"):
        t += sum(c.get("charged_generations", 0) for c in json.loads(p.read_text())["calls"])
    return t


def raw_file(key, group, d, c):
    return WARD / key / "raw" / f"{group}__{d}_{c}.png"


def gen(key, only=None, seed=None):
    c = CLOTHES[key]
    groups = call_groups(key)
    for g, (kind, frames) in groups.items():
        if only and g != only:
            continue
        if all(raw_file(key, g, d, col).exists() for d, col in frames) and seed is None:
            print(f"{key}/{g}: 원본이 이미 있음 — 호출 생략")
            continue
        if total_charged() + 10 > BUDGET_MAX:
            raise SystemExit(f"상한 {BUDGET_MAX}회 초과 예정(지금 {total_charged()}): 중단")
        sd = seed if seed is not None else c["seed"]
        desc = pick(c["desc"], kind) + (FRONT if any(col == "sit" for _, col in frames) else "")
        body = {"description": desc, "frames": [{"image": {"type": "base64", "base64": padded_b64(src_path(kind, d, col)), "format": "png"},
                                                 "size": {"width": 44, "height": 44}} for d, col in frames],
                "image_size": {"width": 44, "height": 44}, "no_background": True, "seed": sd}
        before = balance()
        job = call("POST", "/edit-animation-v2", body)
        jid = job["background_job_id"]
        st = {}
        for _ in range(90):
            time.sleep(5)
            st = call("GET", f"/background-jobs/{jid}")
            if st.get("status") in ("completed", "failed"):
                break
        after = balance()
        m = meta_load(key)
        rec = {"group": g, "endpoint": "/v2/edit-animation-v2", "status": st.get("status"), "seed": sd, "balance_before": before, "balance_after": after,
               "charged_generations": before - after, "usage": (st.get("last_response") or {}).get("usage"), "estimated_generations": job.get("estimated_generations"),
               "request": {k: v for k, v in body.items() if k != "frames"} | {"frames": [f"{kind}/{d}/{col}" for d, col in frames], "pad_36_to_44": PAD}}
        m["calls"].append(rec)
        (WARD / key).mkdir(parents=True, exist_ok=True)
        meta_path(key).write_text(json.dumps(m, ensure_ascii=False, indent=1))
        if st.get("status") != "completed":
            raise SystemExit(f"{key}/{g} 실패: {str(st)[:400]}")
        outs = find_b64_list(st.get("last_response"), [])
        if len(outs) < len(frames):
            raise SystemExit(f"{key}/{g}: 응답 이미지 {len(outs)}개 < 요청 {len(frames)}개")
        outs = outs[-len(frames):]
        (WARD / key / "raw").mkdir(parents=True, exist_ok=True)
        for (d, col), b in zip(frames, outs):
            raw_file(key, g, d, col).write_bytes(base64.b64decode(b))
        print(f"{key}/{g}: 완료, 청구 {before - after}회 (잔여 {after}), 누적 {total_charged()}회")



# ---------------------------------------------------------------- 셀 변환·이미지 조립
def to_cell(rows, c):
    """B.crop과 같은 창으로 16x32를 자르고 알파를 128 기준으로 정리한다. 창 밖 불투명 픽셀 수도 돌려준다(원본은 항상 0)."""
    ox, oy = (B.SIT_WIN_X, B.SIT_WIN_Y) if c == "sit" else (B.WIN_X, B.WIN_Y)
    outside = sum(1 for y, r in enumerate(rows) for x, px in enumerate(r)
                  if px[3] >= 128 and not (ox <= x < ox + W and oy <= y < oy + H))
    return [[B.clean_alpha(tuple(px)) for px in rows[y][ox:ox + W]] for y in range(oy, oy + H)], outside


def cell_orig(kind, d, c):
    return to_cell(B.read_png(src_path(kind, d, c))[2], c)[0]


def cell_edit(key, group, d, c):
    """편집 응답(44x44)을 원본 프레임 좌표로 되돌려 16x32로 자른다. 반환: (셀, 창 밖 픽셀 수)."""
    w, h, rows = B.read_png(raw_file(key, group, d, c))
    if c != "sit":
        rows = [r[PAD:PAD + 36] for r in rows[PAD:PAD + 36]]
    return to_cell(rows, c)


def zoom(rows, z=4):
    return [[p for p in r for _ in range(z)] for r in rows for _ in range(z)]


def on_bg(cell, bg=(190, 190, 190, 255)):
    return [[p if p[3] else bg for p in r] for r in cell]


def checker(cell):
    a, b = (150, 205, 150, 255), (170, 220, 170, 255)
    return [[p if p[3] else (a if (x + y) % 2 == 0 else b) for x, p in enumerate(r)] for y, r in enumerate(cell)]


def hstack(panels, gap=2, gapc=(255, 255, 255, 255)):
    return [sum(([*(p[y])] + [gapc] * gap for p in panels), [])[:-gap] if gap else sum((list(p[y]) for p in panels), []) for y in range(len(panels[0]))]


def vstack(blocks, gap=2, gapc=(255, 255, 255, 255)):
    out = []
    for i, b in enumerate(blocks):
        if i:
            out += [[gapc] * len(b[0]) for _ in range(gap)]
        out += b
    return out


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    B.write_png(path, len(rows[0]), len(rows), rows)



# ---------------------------------------------------------------- 레이어 떼기
THR = 20  # 색이 '달라졌다'고 보는 RGB 채널 최대 차이(알파는 128 기준 이진화 후 비교)
EMPTY = (0, 0, 0, 0)


def blank():
    return [[EMPTY] * W for _ in range(H)]


def px_count(cell):
    return sum(1 for r in cell for p in r if p[3])


def differ(p, q):
    if p[3] == 0 and q[3] == 0:
        return False
    if (p[3] == 0) != (q[3] == 0):
        return True
    return max(abs(p[i] - q[i]) for i in range(3)) > THR


def hue_in(px, spec):
    """spec = (색상 시작, 끝, 최소 채도, 최소 밝기[, 최대 밝기[, 최대 채도]]). 시작 > 끝이면 0°를 걸친 구간."""
    if isinstance(spec[0], (tuple, list)):  # 여러 색 구간 중 하나(예: 남색 모자 + 크림색 털 테두리)
        return any(hue_in(px, sp) for sp in spec)
    lo, hi, smin, vmin = spec[:4]
    vmax = spec[4] if len(spec) > 4 else 1.0
    smax = spec[5] if len(spec) > 5 else 1.0
    h, s, v = B.hsv(px)
    return px[3] > 0 and smin <= s <= smax and vmin <= v <= vmax and (lo <= h <= hi if lo <= hi else (h >= lo or h <= hi))


def is_jacket(px, kind, y):
    return bool(px[3]) and B.group(px, kind, y) == "jacket" and B.hsv(px)[2] >= 0.3


def is_part(px, kind, y, part):
    if not px[3]:
        return False
    if part == "top":
        return is_jacket(px, kind, y)
    if part == "bottom":
        return B.group(px, kind, y) == "pants" and B.hsv(px)[2] >= 0.15
    return False


def part_rows(orig, kind, part):
    ys = [y for y in range(H) for x in range(W) if is_part(orig[y][x], kind, y, part)]
    return (min(ys), max(ys)) if ys else (0, 0)


def neighbors(x, y):
    return [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H]


def layer_zone(orig, edit, kind, part, ext_hue=None):
    """상의·하의 레이어(방식 B): 원본과 달라진 불투명 픽셀 + 부위 구역(원본 재킷/바지 색 영역의 행별 가로 범위 ±1) 안의 편집 픽셀 전체.
    구역 안이라도 '편집==원본이고 원본이 다른 부위(머리·재킷·바지)의 재채색 대상 색'인 픽셀은 뺀다(변형에서 그 부위 색이 살도록).
    긴 옷은 구역 아래로 내려오므로, 구역 아래는 새 옷 색 키(ext_hue) 픽셀과 그 가장자리 어두운 외곽선만 더한다(다리 색 잡음은 제외)."""
    y0, y1 = part_rows(orig, kind, part)
    other = {"top": ("pants", "hair"), "bottom": ("jacket", "hair")}[part]
    layer = blank()
    ymin = y0 - (1 if part == "bottom" else 0)
    for y in range(ymin, H):
        for x in range(W):
            if edit[y][x][3] and differ(orig[y][x], edit[y][x]) and (y <= y1 or ext_hue is None):
                layer[y][x] = edit[y][x]
    for y in range(max(0, y0), y1 + 1):
        xs = [x for x in range(W) if is_part(orig[y][x], kind, y, part)]
        if not xs:
            continue
        for x in range(max(0, min(xs) - 1), min(W, max(xs) + 2)):
            e = edit[y][x]
            if not e[3]:
                continue
            if not differ(orig[y][x], e) and B.group(orig[y][x], kind, y) in other:
                continue
            layer[y][x] = e
    if ext_hue is not None:
        key = {(x, y) for y in range(y1 + 1, H) for x in range(W) if hue_in(edit[y][x], ext_hue)}
        for x, y in key:
            layer[y][x] = edit[y][x]
        for y in range(y1 + 1, H):
            for x in range(W):
                e = edit[y][x]
                if e[3] and not layer[y][x][3] and B.hsv(e)[2] < 0.3 and differ(orig[y][x], e) and any(n in key for n in neighbors(x, y)):
                    layer[y][x] = e
    return layer


def is_skin(px):
    h, sat, v = B.hsv(px)
    return px[3] > 0 and (h <= 30 or h >= 350) and 0.1 <= sat <= 0.6 and v >= 0.6


def layer_key(orig, edit, spec, hand=False):
    """모자·가방 레이어: 새 물건 색 키이면서 원본과 달라진 픽셀 + 그 가장자리의 달라진 어두운 외곽선.
    hand=True(손에 드는 가방)이면 물건에 닿은 달라진 살색(손가락이 손잡이를 쥔 모양)도 더한다."""
    layer = blank()
    key = {(x, y) for y in range(H) for x in range(W) if hue_in(edit[y][x], spec) and differ(orig[y][x], edit[y][x])}
    for x, y in key:
        layer[y][x] = edit[y][x]
    for y in range(H):
        for x in range(W):
            e = edit[y][x]
            if e[3] and not layer[y][x][3] and differ(orig[y][x], e) and (B.hsv(e)[2] < 0.3 or (hand and is_skin(e))) \
                    and any(n in key for n in neighbors(x, y)):
                layer[y][x] = e
    return layer


def components(layer):
    seen, comps = set(), []
    for y in range(H):
        for x in range(W):
            if layer[y][x][3] and (x, y) not in seen:
                comp, stack = [], [(x, y)]
                seen.add((x, y))
                while stack:
                    cx, cy = stack.pop()
                    comp.append((cx, cy))
                    for n in neighbors(cx, cy):
                        if layer[n[1]][n[0]][3] and n not in seen:
                            seen.add(n)
                            stack.append(n)
                comps.append(comp)
    return comps


def clean_layer(layer, min_frac=0.0, y_min=0):
    """정리: y_min 위 제거, 8방향 이웃 없는 외톨이 제거, 가장 큰 덩어리의 min_frac 배보다 작은 덩어리 제거(모자·가방의 잡음)."""
    keep = blank()
    comps = [c for c in components(layer) if len(c) >= 2]
    if not comps:
        return keep
    big = max(len(c) for c in comps)
    for c in comps:
        if len(c) < big * min_frac:
            continue
        for x, y in c:
            if y >= y_min:
                keep[y][x] = layer[y][x]
    return keep


def shift_layer(layer, dx, dy):
    """레이어를 (dx, dy) 옮긴다. 반환: (새 레이어, 칸 밖으로 잘린 픽셀 수)."""
    out, clipped = blank(), 0
    for y in range(H):
        for x in range(W):
            if layer[y][x][3]:
                X, Y = x + dx, y + dy
                if 0 <= X < W and 0 <= Y < H:
                    out[Y][X] = layer[y][x]
                else:
                    clipped += 1
    return out, clipped


def head_anchor(cell, band=6):
    """머리 꼭대기 y와, 그 아래 band행 불투명 픽셀의 가로 중심(실수)."""
    pts = [(x, y) for y in range(H) for x in range(W) if cell[y][x][3]]
    top = min(y for _, y in pts)
    xs = [x for x, y in pts if y < top + band]
    return top, (min(xs) + max(xs)) / 2


def fill_uncovered(orig, layer, kind, part):
    """원본 부위 색 픽셀인데 레이어가 비어 있으면(편집이 그 자리를 투명하게 비움) 변형 색이 비치므로, 가까운(3칸 안) 레이어 픽셀 색으로 메운다."""
    out = [r[:] for r in layer]
    for y in range(H):
        for x in range(W):
            if is_part(orig[y][x], kind, y, part) and not layer[y][x][3]:
                best = None
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        X, Y = x + dx, y + dy
                        if 0 <= X < W and 0 <= Y < H and layer[Y][X][3]:
                            d2 = dx * dx + dy * dy
                            if best is None or d2 < best[0]:
                                best = (d2, layer[Y][X])
                if best:
                    out[y][x] = best[1]
    return out


def extract(c, orig, edit, kind):
    """편집 결과 한 장에서 옷 종류에 맞는 레이어 하나(정리 전 단계 포함)를 만든다."""
    part = c["part"]
    if part in ("top", "bottom"):
        lay = layer_zone(orig, edit, kind, part, pick(c.get("ext_hue"), kind))
        y0, _ = part_rows(orig, kind, part)
        lay = clean_layer(lay, 0.0, y0 - (1 if part == "bottom" else 0))
        if pick(c.get("drop_jacket"), kind):  # T48: 편집이 재킷 단 노랑·주황을 하의 레이어에 섞은 픽셀을 지운다(다른 색 변형 위에서 노란 점으로 비침)
            lay = [[blank()[0][0] if hue_in(px, (32, 62, 0.5, 0.55)) else px for px in row] for row in lay]
        lay = fill_uncovered(orig, lay, kind, part)
        if part == "bottom" and kind == "f":  # T51: 여자 원본 얼굴의 남색·진한 점이 '바지색'으로 잡혀 하의 레이어가 얼굴에 새어 든다 → 허리(16행) 위를 자른다(상의 레이어는 원래 16행부터)
            lay = [[px if y >= 16 else blank()[0][0] for px in row] for y, row in enumerate(lay)]
        return lay
    lay = clean_layer(layer_key(orig, edit, pick(c["key_hue"], kind), c["part"] == "bag"), c.get("min_frac", 0.2))
    if c.get("tint"):  # T62: 색 키로 고른 픽셀의 색상·채도를 지정값으로, 밝기는 배율로 바꾼다(뿔이 살색처럼 연하게 나와 갈색으로)
        th, ts, tv = c["tint"]
        lay = [[px if not px[3] or B.hsv(px)[2] < 0.3 else tuple(round(u * 255) for u in colorsys.hsv_to_rgb(th / 360, ts, min(1.0, B.hsv(px)[2] * tv))) + (px[3],) for px in row] for row in lay]
    return lay


def fill_sparse_frames(cells, kind, min_px=8, frac=0.5):
    """손에 드는 가방은 편집이 어떤 프레임에서 가방을 거의 안 그리는 경우가 있다(몸 뒤·다리에 가려짐). 그 방향의 중앙값 픽셀 수의
    frac 배(최소 min_px) 미만인 걷기 프레임은, 같은 방향에서 가장 가까운 정상 프레임의 레이어를 머리 위치 차이만큼 옮겨 채운다. 채운 프레임 수를 돌려준다."""
    filled = 0
    for d in DIRS:
        counts = {col: px_count(cells[(d, col)]) for col in range(COLS)}
        med = sorted(counts.values())[COLS // 2]
        ok = [col for col, n in counts.items() if n >= max(min_px, frac * med)]
        if not ok:
            continue
        for col in range(COLS):
            if col in ok:
                continue
            src = min(ok, key=lambda x: abs(x - col))
            (t0, x0), (t1, x1) = head_anchor(cell_orig(kind, d, src)), head_anchor(cell_orig(kind, d, col))
            cells[(d, col)], _ = shift_layer(cells[(d, src)], int(round(x1 - x0)), t1 - t0)
            filled += 1
    return filled


# ---------------------------------------------------------------- 옷 한 벌 → 레이어 셀 모음
def layers_for(key, kind):
    """{(방향, 열): 16x32 레이어 셀}, 열 0~6 + 'sit'. 반환: (셀 모음, 통계)."""
    c = CLOTHES[key]
    if c["method"] == "recolor":
        return knit_layers(c, kind)
    cells, stats = {}, {"edit_px_outside_window": 0, "shift_clipped_px": 0}
    cols =list(range(COLS)) + (["sit"] if c["sit"] else [])
    if c["method"] == "hybrid":
        for d in DIRS:
            om = cell_orig("m", d, 0)
            em, out = cell_edit(key, "m_h", d, 0)
            stats["edit_px_outside_window"] += out
            lay0 = extract(c, om, em, "m")
            t0, x0 = head_anchor(om)
            for col in range(COLS):
                of = cell_orig(kind, d, col)
                t1, x1 = head_anchor(of)
                cells[(d, col)], cl = shift_layer(lay0, int(round(x1 - x0)), t1 - t0)
                stats["shift_clipped_px"] += cl
        if c["sit"]:
            om = cell_orig("m", "south", "sit")
            em, out = cell_edit(key, "m_h", "south", "sit")
            stats["edit_px_outside_window"] += out
            lay0 = extract(c, om, em, "m")
            of = cell_orig(kind, "south", "sit")
            (t0, x0), (t1, x1) = head_anchor(om), head_anchor(of)
            cells[("south", "sit")], cl = shift_layer(lay0, int(round(x1 - x0)), t1 - t0)
            stats["shift_clipped_px"] += cl
        return cells, stats
    src_kind = kind if raw_file(key, f"{kind}_a", "south", 0).exists() else "m"  # 이 몸으로 편집한 원본이 없으면 남자 몸 레이어를 옮겨 쓴다(하이브리드)
    for d in DIRS:
        for col in cols:
            if col == "sit" and d != "south":
                continue
            group = f"{src_kind}_a" if d in ("south", "east") else f"{src_kind}_b"
            orig_src = cell_orig(src_kind, d, col)
            edit, out = cell_edit(key, group, d, col)
            stats["edit_px_outside_window"] += out
            lay = extract(c, orig_src, edit, src_kind)
            if src_kind != kind:  # 다른 몸에서 뗀 레이어를 머리 위치 차이만큼 옮겨 얹는다
                (t0, x0), (t1, x1) = head_anchor(orig_src), head_anchor(cell_orig(kind, d, col))
                lay, cl = shift_layer(lay, int(round(x1 - x0)), t1 - t0)
                stats["shift_clipped_px"] += cl
            cells[(d, col)] = lay
    if c["part"] == "bag":
        stats["filled_frames"] = fill_sparse_frames(cells, kind)
    return cells, stats


def knit_cell(cell, hue, stripes):
    """집업 레이어 한 칸 → 니트: 흰색(지퍼·소매 줄)은 바탕 초록, 붉은 계열은 초록 계열로(밝기 유지), 어두운 외곽선은 그대로.
    그 칸 레이어 맨 윗줄에서 stripes 행 아래의 가로 한 줄씩을 흰색으로 칠한다(외곽선은 건드리지 않음)."""
    ys = [y for y in range(H) for x in range(W) if cell[y][x][3]]
    if not ys:
        return cell
    top = min(ys)
    out = blank()
    for y in range(H):
        for x in range(W):
            px = cell[y][x]
            if not px[3]:
                continue
            h, sat, v = B.hsv(px)
            if v < 0.3:
                out[y][x] = px
                continue
            if sat < 0.25 and v > 0.6:  # 흰 지퍼·소매 줄 → 바탕색
                sat, v = 0.78, 0.66
            r, g, b = colorsys.hsv_to_rgb(hue / 360, min(1.0, sat * 0.9), v * 0.82)
            out[y][x] = (round(r * 255), round(g * 255), round(b * 255), px[3])
    for off in stripes:
        y = top + off
        if y < H:
            for x in range(W):
                if out[y][x][3] and B.hsv(out[y][x])[2] >= 0.3:
                    out[y][x] = (250, 248, 244, out[y][x][3])
    return out


def knit_layers(c, kind):
    src = read_layers(c["base"], kind)
    return {k: knit_cell(v, c["hue"], c["stripes"]) for k, v in src.items()}, {"edit_px_outside_window": 0, "shift_clipped_px": 0}


def sheet_of(cells):
    rows = [[] for _ in range(H * len(DIRS))]
    for r, d in enumerate(DIRS):
        for col in range(COLS):
            cell = cells[(d, col)]
            for y in range(H):
                rows[r * H + y] += cell[y]
    return rows


def out_paths(key, kind, root=OUT_ROOT):
    c = CLOTHES[key]
    base = root / OUT_SUB[c["part"]]
    return base / f"{key}_{kind}.png", base / f"{key}_{kind}_sit.png"


def build(keys=None, root=OUT_ROOT):
    report = {}
    for key in keys or list(CLOTHES):
        c = CLOTHES[key]
        for kind in c["kinds"]:
            try:
                cells, stats = layers_for(key, kind)
            except FileNotFoundError as e:
                print(f"{key}_{kind}: 원본 없음({Path(e.filename).name}) — 건너뜀")
                continue
            # 챙이 16칸 창보다 1px 넓은 모자(중절모·야구모자)는 창 밖 가장자리 몇 픽셀이 잘린다(허용, 방향별 ≤ 8px 합 ≤ 16). 그 밖은 오류
            hat_clip_ok = c["part"] == "hat" and stats["edit_px_outside_window"] <= c.get("clip_ok", 16) and stats["shift_clipped_px"] <= c.get("shift_ok", 0)
            if (stats["edit_px_outside_window"] or stats["shift_clipped_px"]) and not hat_clip_ok:
                raise SystemExit(f"{key}_{kind}: 창 밖/칸 밖으로 나간 픽셀 {stats}")
            if stats["edit_px_outside_window"]:
                print(f"{key}_{kind}: 챙 가장자리 {stats['edit_px_outside_window']}px 창 밖 잘림(허용)")
            sheet, sit = out_paths(key, kind, root)
            B.write_png(sheet, W * COLS, H * len(DIRS), sheet_of(cells))
            if c["sit"]:
                B.write_png(sit, W, H, cells[("south", "sit")])
            report[f"{key}_{kind}"] = {"layer_px": {f"{d}/{col}": px_count(cells[(d, col)]) for d in DIRS for col in range(COLS)}}
            print(f"{key}_{kind}: 레이어 시트 {W * COLS}x{H * len(DIRS)}" + (" + 앉기" if c["sit"] else "") + f" → {sheet.parent}")
    return report


# ---------------------------------------------------------------- 확인 시트(사람이 볼 것)
ORDER = {"bottom": 0, "top": 1, "bag": 2, "hat": 3}  # 겹침 순서: 몸 → 하의 → 상의 → 가방 → 모자
SPIKE_SKIRT = ROOT / "tools" / "third_party" / "pixellab_wardrobe_spike" / "raw" / "round2"
SKIRT_DEF = dict(part="bottom", kinds=("f",))  # 2차 검증 치마(여, south·east 걷기 원본만 있음). 확인 시트 전용, 산출물 아님


def read_layer_sheet(path):
    w, h, rows = B.read_png(path)
    return {(d, col): [r[col * W:(col + 1) * W] for r in rows[ri * H:(ri + 1) * H]] for ri, d in enumerate(DIRS) for col in range(COLS)}


def read_layers(key, kind, root=OUT_ROOT):
    """산출물 PNG에서 {(방향, 열): 셀}과 앉기 셀(없으면 None)을 읽는다."""
    sheet, sit = out_paths(key, kind, root)
    cells = read_layer_sheet(sheet)
    sit_cell = B.read_png(sit)[2] if sit.exists() else None
    if sit_cell is not None:
        cells[("south", "sit")] = sit_cell
    return cells


def skirt_layers():
    """2차 검증 치마(여): south·east 걷기 7프레임 레이어. 확인 시트의 '롱패딩+기존 치마' 조합용."""
    cells = {}
    for d in ("south", "east"):
        for col in range(COLS):
            orig = cell_orig("f", d, col)
            edit = to_cell(B.read_png(SPIKE_SKIRT / f"r2_f_skirt__{d}_{col}.png")[2], col)[0]
            cells[(d, col)] = extract(SKIRT_DEF, orig, edit, "f")
    return cells


def body_cell(kind, d, col, variant):
    return B.recolor_cell([r[:] for r in cell_orig(kind, d, col)], kind, variant)


def compose(kind, d, col, variant, layer_list):
    """몸 위에 (부위, 셀 모음) 목록을 겹침 순서대로 얹는다."""
    cell = body_cell(kind, d, col, variant)
    for part, cells in sorted(layer_list, key=lambda t: ORDER[t[0]]):
        lay = cells.get((d, col))
        if lay:
            cell = [[lay[y][x] if lay[y][x][3] else cell[y][x] for x in range(W)] for y in range(H)]
    return cell


def sheet_block(kind, variant, layer_list, z=4):
    """4방향 × (대기+걷기 6) + 앉기 줄. 몸 + 겹친 레이어."""
    rows = []
    for d in DIRS:
        rows.append(hstack([zoom(on_bg(compose(kind, d, c, variant, layer_list)), z) for c in range(COLS)], gap=1))
    sit = zoom(on_bg(compose(kind, "south", "sit", variant, layer_list)), z)
    total = COLS * W * z + (COLS - 1)
    filler = [[(255, 255, 255, 255)] * (total - len(sit[0]) - 1) for _ in sit]
    rows.append(hstack([sit, filler], gap=1))
    return vstack(rows, gap=1)


def gif_write(path, frames, delay_cs=8):
    """표준 라이브러리 GIF89a(무한 반복). LZW는 코드 길이가 늘지 않게 200코드마다 CLEAR를 넣는 단순 방식."""
    h, w = len(frames[0]), len(frames[0][0])
    cols = sorted({tuple(p[:3]) for f in frames for r in f for p in r})
    q = 0
    while len(cols) > 256:
        q += 1
        cols = sorted({(c[0] >> q << q, c[1] >> q << q, c[2] >> q << q) for c in cols})
    idx = {c: i for i, c in enumerate(cols)}

    def ix(p):
        c = tuple(p[:3])
        return idx[(c[0] >> q << q, c[1] >> q << q, c[2] >> q << q)] if q else idx[c]

    pal = b"".join(bytes(c) for c in cols) + b"\0\0\0" * (256 - len(cols))
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", w, h, 0xF7, 0, 0) + pal)
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    for f in frames:
        out += b"\x21\xf9\x04\x04" + struct.pack("<H", delay_cs) + b"\x00\x00"
        out += b"\x2c" + struct.pack("<HHHHB", 0, 0, w, h, 0) + b"\x08"
        data = [ix(p) for r in f for p in r]
        bits, nb, buf = 0, 0, bytearray()

        def emit(code):
            nonlocal bits, nb
            bits |= code << nb
            nb += 9
            while nb >= 8:
                buf.append(bits & 255)
                bits >>= 8
                nb -= 8

        for i, v in enumerate(data):
            if i % 200 == 0:
                emit(256)
            emit(v)
        emit(257)
        if nb:
            buf.append(bits & 255)
        for i in range(0, len(buf), 255):
            chunk = buf[i:i + 255]
            out += bytes([len(chunk)]) + bytes(chunk)
        out += b"\x00"
    out += b"\x3b"
    path.write_bytes(bytes(out))


def preview():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    have = {}
    for key, c in CLOTHES.items():
        for kind in c["kinds"]:
            if out_paths(key, kind)[0].exists():
                have[(key, kind)] = (c["part"], read_layers(key, kind))
    # 1. 옷마다: 남·여 × 변형 0·3
    for key, c in CLOTHES.items():
        blocks = [sheet_block(kind, v, [have[(key, kind)]]) for kind in c["kinds"] for v in (0, 3) if (key, kind) in have]
        if blocks:
            half = 2 if len(blocks) >= 2 else 1
            grid = [hstack(blocks[i:i + half], gap=8) for i in range(0, len(blocks), half)]
            write_rows(PREVIEW / f"item_{key}.png", vstack(grid, gap=8))
    # 2. 조합
    def L(key, kind):
        return have[(key, kind)] if (key, kind) in have else None
    combos = [("m_padding_jogger", "m", ["top_padding", "bottom_jogger"]),
              ("m_padding_beanie_briefcase", "m", ["top_padding", "hat_beanie", "bag_briefcase"]),
              ("f_padding_beanie_briefcase", "f", ["top_padding", "hat_beanie", "bag_briefcase"]),
              ("m_padding_trapper_backpack", "m", ["top_padding", "hat_trapper", "bag_backpack"]),  # T47: 가장 화려한(부피 큰) 조합
              ("f_padding_trapper_backpack", "f", ["top_padding", "hat_trapper", "bag_backpack"]),
              ("m_suit_fedora_shopping", "m", ["top_suit", "bottom_slacks", "hat_fedora", "bag_shopping"]),
              ("f_coat_earmuff_tote", "f", ["top_coat", "bottom_slacks", "hat_earmuff", "bag_tote"]),
              ("m_tshirt_shorts_cap_cross", "m", ["top_tshirt", "bottom_shorts", "hat_cap", "bag_cross"]),
              ("m_knit_santa", "m", ["top_knit", "hat_santa", "bottom_slacks"]),  # T62 겨울 한정
              ("f_knit_santa", "f", ["top_knit", "hat_santa", "bottom_slacks"]),
              ("m_knit_reindeer", "m", ["top_knit", "hat_reindeer", "bottom_jogger"]),
              ("f_knit_reindeer", "f", ["top_knit", "hat_reindeer", "bottom_skirt"])]
    for name, kind, keys in combos:
        layers = [L(k, kind) for k in keys if L(k, kind)]
        if layers:
            write_rows(PREVIEW / f"combo_{name}.png", hstack([sheet_block(kind, v, layers) for v in (0, 3)], gap=8))
    if L("top_padding", "f"):  # 롱패딩 + 2차 검증 치마(south·east만): 긴 상의가 하의를 덮는 순서 확인
        sk = have.get(("bottom_skirt", "f")) or ("bottom", skirt_layers())  # T48: 실제 치마가 있으면 그것을 쓴다
        rows = []
        for d in ("south", "east"):
            for v in (0, 3):
                rows.append(hstack([zoom(on_bg(compose("f", d, c, v, [sk])), 4) for c in range(COLS)] + [zoom(on_bg(compose("f", d, c, v, [sk, L("top_padding", "f")])), 4) for c in range(COLS)], gap=1))
        write_rows(PREVIEW / "combo_f_padding_skirt.png", vstack(rows, gap=2))
    # 3. 걷기 GIF 4배: 롱패딩+비니+서류가방 (4방향을 가로로 나란히)
    for kind in ("m", "f"):
        layers = [L(k, kind) for k in ("top_padding", "hat_beanie", "bag_briefcase") if L(k, kind)]
        if layers:
            frames = [hstack([zoom(on_bg(compose(kind, d, c, 0, layers)), 4) for d in DIRS], gap=4) for c in range(1, COLS)]
            gif_write(PREVIEW / f"walk_{kind}_padding_beanie_briefcase.gif", frames)
    for kind in ("m", "f"):  # T47: 가장 화려한 조합(롱패딩+방한 털모자+백팩) 걷기 GIF
        layers = [L(k, kind) for k in ("top_padding", "hat_trapper", "bag_backpack") if L(k, kind)]
        if layers:
            frames = [hstack([zoom(on_bg(compose(kind, d, c, 0, layers)), 4) for d in DIRS], gap=4) for c in range(1, COLS)]
            gif_write(PREVIEW / f"walk_{kind}_padding_trapper_backpack.gif", frames)
    # 4. 앉기 조합: 모든 레이어를 얹은 앉은 모습
    blocks = []
    for kind in ("m", "f"):
        for v in (0, 3):
            layers = [L(k, kind) for k in ("top_padding", "bottom_jogger", "hat_beanie", "bag_briefcase") if L(k, kind)]
            blocks.append(zoom(on_bg(compose(kind, "south", "sit", v, layers)), 8))
            blocks.append(zoom(on_bg(compose(kind, "south", "sit", v, [])), 8))
    write_rows(PREVIEW / "sit_combo.png", hstack(blocks, gap=6))
    print(f"확인 시트 → {PREVIEW}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["balance"]:
        print(balance())
    elif a[:1] == ["gen"] and len(a) >= 2:
        sd = int(a[a.index("--seed") + 1]) if "--seed" in a else None
        rest = [x for i, x in enumerate(a[2:]) if x != "--seed" and (i == 0 or a[2:][i - 1] != "--seed")]
        gen(a[1], rest[0] if rest else None, sd)
    elif a[:1] == ["build"]:
        rest = a[1:]
        out_root = OUT_ROOT
        if "--out" in rest:  # 다른 폴더에 쓰기(테스트용, 산출물 덮어쓰기 아님)
            i = rest.index("--out")
            out_root = Path(rest[i + 1])
            rest = rest[:i] + rest[i + 2:]
        build(rest or None, out_root)
    elif a[:1] == ["preview"]:
        preview()
    else:
        raise SystemExit(__doc__)

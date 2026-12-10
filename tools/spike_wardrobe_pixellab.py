#!/usr/bin/env python3
"""기술 검증(spike, ADR-073): PixelLab으로 기존 캐릭터의 '옷만' 바꾸고 자세는 유지할 수 있는가? (표준 라이브러리만, 앱 코드·기존 에셋은 건드리지 않음)

방식: 원본 36x36 프레임(대기 + 걷기 6, 앉기 44x44)을 PixelLab 편집 API로 옷만 바꾼 뒤,
      build_character_pixellab.py와 똑같은 변환(창 자르기·알파 정리·16x32)을 거쳐 원본과 달라진 픽셀만 투명 레이어로 떼어
      다른 색 변형(원본의 재채색 변형 3번) 위에 얹어 본다.
키: 환경변수 PIXEL_LAB_API_KEY 또는 루트 .env (읽기만 하고 출력·저장하지 않는다).
출력: tools/third_party/pixellab_wardrobe_spike/ (raw/ 원본 응답 PNG, params.json 요청·usage·누적 호출 기록, compare_*.png, walk_*.gif)

실행:  python3 tools/spike_wardrobe_pixellab.py balance                      (잔여 생성 횟수 조회, 차감 없음)
       python3 tools/spike_wardrobe_pixellab.py run <시험이름>                (API 호출 → raw/ 저장 + params.json 기록; 시험 목록은 TRIALS)
       python3 tools/spike_wardrobe_pixellab.py analyze <시험이름>...         (API 호출 없음: 지표 계산·레이어 추출·compare_<이름>.png·GIF 생성)
"""
import base64
import colorsys
import json
import os
import struct
import sys
import time
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_character_pixellab as B  # noqa: E402  (같은 변환·재채색 규칙 재사용)

OUT = ROOT / "tools" / "third_party" / "pixellab_wardrobe_spike"
RAW = OUT / "raw"
API = "https://api.pixellab.ai/v2"
SIT_DIR = ROOT / "tools" / "third_party" / "pixellab_sit"
BUDGET_MAX = 40  # 1차 검증 상한(호출 수 기준). 2차(round2)는 R2_BUDGET_GEN(생성 횟수)로 따로 제한
R2_BUDGET_GEN = 70  # 2차 하드 상한(크레딧 실측 차감 합)

NAVY_SUIT = ("navy blue business suit blazer jacket with lapels over the white shirt, replace only the mustard yellow jacket, "
             "keep the same pose, head, face, hair, hands, jeans and shoes exactly the same, same thick dark outline, flat colors")
BEIGE_COAT = ("long beige trench coat that reaches down to the knees over the white shirt, replace only the mustard yellow jacket, "
              "keep the same pose, head, face, hair, hands and shoes exactly the same, same thick dark outline, flat colors")

# 시험 정의: kind(m/f), 사용할 프레임 목록 [(방향, 열)] 열 0=대기(rotations), 1~6=걷기, 'sit'=앉기
def _frames(dirs, sit=False):
    fr = [(d, c) for d in dirs for c in range(7)]
    return fr + ([("south", "sit")] if sit else [])

TRIALS = {
    # 방식 A: edit-animation-v2 (여러 프레임 일괄 편집, 프레임 간 일관성 유지가 목적)
    "a_m_south": dict(endpoint="edit-animation-v2", kind="m", frames=_frames(["south"]), desc=NAVY_SUIT, seed=1),
    # 36x36 걷기 프레임을 44x44 캔버스 가운데(여백 4px)에 얹어 앉기(44x44)와 한 번에 보낸다(분석 때 되돌려 자른다).
    "a_m_east_sit": dict(endpoint="edit-animation-v2", kind="m", frames=_frames(["east"]) + [("south", "sit")], desc=NAVY_SUIT, seed=1, pad=4),
    "a_f_coat": dict(endpoint="edit-animation-v2", kind="f", frames=_frames(["south", "east"], sit=True), desc=BEIGE_COAT, seed=1, pad=4),
    # 여자 앉기가 첫 시험에서 뒷모습으로 뒤집혀 시드·문구만 바꿔 다시 시험(앉기 + 정면 대기 2프레임).
    "a_f_sit_retry": dict(endpoint="edit-animation-v2", kind="f", frames=[("south", "sit"), ("south", 0)], seed=2, pad=4,
                          desc=BEIGE_COAT + ", the character keeps facing the viewer with the face visible, front view, seated pose unchanged"),
}

# ---- 2차 검증(round2): 방향 west·north, 하의, 모자 (a)
def _fr2(spec):
    return [(d, c) for d, cols in spec for c in cols]

SUIT_FULL = NAVY_SUIT
SKIRT = ("knee-length maroon A-line skirt that flares out like a trapezoid, replace only the navy blue jeans, bare skin legs below the skirt, "
         "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt and shoes exactly the same, same thick dark outline, flat colors")
JOGGER = ("black jogger sweatpants tapered tight at the ankles, replace only the navy blue jeans, "
          "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt and shoes exactly the same, same thick dark outline, flat colors")
CAP = ("a plain red baseball cap worn on the head covering the top of the hair, brim pointing the way the face looks, add only the cap, "
       "keep the same pose, face, hair below the cap, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, same thick dark outline, flat colors")
BACKPACK = ("a green backpack with two shoulder straps worn on the back, add only the backpack, "
            "keep the same pose, head, face, hair, hands, mustard yellow jacket, white shirt, jeans and shoes exactly the same, same thick dark outline, flat colors")
R2 = dict(endpoint="edit-animation-v2", sub="round2", seed=1)
TRIALS.update({
    "r2_m_wn": dict(R2, kind="m", frames=_fr2([("west", range(7)), ("north", range(7)), ("south", [0]), ("east", [0])]), desc=NAVY_SUIT),
    "r2_f_skirt": dict(R2, kind="f", frames=_fr2([("south", range(7)), ("east", range(7)), ("west", [0]), ("north", [0])]), desc=SKIRT),
    "r2_m_bag": dict(R2, kind="m", frames=_fr2([("east", range(7)), ("north", range(7)), ("south", [0]), ("west", [0])]), desc=BACKPACK),
    "r2_m_cap": dict(R2, kind="m", frames=_fr2([("south", range(7)), ("east", range(7)), ("west", [0]), ("north", [0])]), desc=CAP),
})


# ---------------------------------------------------------------- API
def key():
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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-spike/1"},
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


def meta_load():
    p = OUT / "params.json"
    return json.loads(p.read_text()) if p.exists() else {"calls": [], "trials": {}}


def meta_save(m):
    (OUT / "params.json").write_text(json.dumps(m, ensure_ascii=False, indent=1))


def src_path(kind, d, c):
    base = B.SRCS[kind]
    if c == "sit":
        return SIT_DIR / f"{kind}_sit_south.png"
    if c == 0:
        return base / "rotations" / f"{d}.png"
    return base / "animations" / "walking" / d / f"frame_{c - 1:03d}.png"


def b64png(path, pad=0, canvas=None):
    if not pad or B.read_png(path)[0] == canvas:
        return {"type": "base64", "base64": base64.b64encode(path.read_bytes()).decode(), "format": "png"}
    w, h, rows = B.read_png(path)
    empty = (0, 0, 0, 0)
    out = [[empty] * canvas for _ in range(canvas)]
    for y in range(h):
        for x in range(w):
            out[y + pad][x + pad] = rows[y][x]
    tmp = RAW / "_pad_tmp.png"
    B.write_png(tmp, canvas, canvas, out)
    data = base64.b64encode(tmp.read_bytes()).decode()
    tmp.unlink()
    return {"type": "base64", "base64": data, "format": "png"}


def raw_dir(t):
    return RAW / t["sub"] if t.get("sub") else RAW


def run(name):
    t = TRIALS[name]
    m = meta_load()
    used = len(m["calls"])
    if used >= BUDGET_MAX + 40:
        raise SystemExit("호출 수 상한 도달: 중단")
    r2 = sum(c["charged_generations"] for c in m["calls"] if c.get("sub") == "round2")
    if t.get("sub") == "round2" and r2 + 10 > R2_BUDGET_GEN:
        raise SystemExit(f"2차 검증 상한 {R2_BUDGET_GEN}회 초과 예정(지금까지 {r2}): 중단")
    frames = t["frames"]
    sizes = {B.read_png(src_path(t["kind"], d, c))[:2] for d, c in frames}
    pad = t.get("pad", 0)
    if len(sizes) != 1 and not pad:
        raise SystemExit(f"한 호출에 크기가 다른 프레임을 섞을 수 없음: {sizes}")
    w, h = max(sizes)
    RAW.mkdir(parents=True, exist_ok=True)
    rd = raw_dir(t)
    rd.mkdir(parents=True, exist_ok=True)
    ep = t["endpoint"]
    imgs = [b64png(src_path(t["kind"], d, c), pad, w) for d, c in frames]
    if ep == "edit-animation-v2":
        body = {"description": t["desc"], "frames": [{"image": i, "size": {"width": w, "height": h}} for i in imgs],
                "image_size": {"width": w, "height": h}, "no_background": True, "seed": t["seed"]}
    elif ep == "edit-images-v2":
        body = {"method": "edit_with_text", "description": t["desc"],
                "edit_images": [{"image": i, "width": w, "height": h} for i in imgs],
                "image_size": {"width": w, "height": h}, "no_background": True, "seed": t["seed"]}
    else:
        raise SystemExit("알 수 없는 엔드포인트")
    before = balance()
    job = call("POST", "/" + ep, body)
    jid = job["background_job_id"]
    st = {}
    for _ in range(90):
        time.sleep(5)
        st = call("GET", f"/background-jobs/{jid}")
        if st.get("status") in ("completed", "failed"):
            break
    after = balance()
    rec = {"trial": name, "sub": t.get("sub"), "endpoint": "/v2/" + ep, "status": st.get("status"), "balance_before": before, "balance_after": after,
           "charged_generations": before - after, "usage": (st.get("last_response") or {}).get("usage"),
           "estimated_generations": job.get("estimated_generations")}
    # 키·이미지 데이터는 기록하지 않는다(이미지는 파일 경로로 대체).
    req = {k: v for k, v in body.items() if k not in ("frames", "edit_images")}
    req["frames"] = [f"{t['kind']}/{d}/{c}" for d, c in frames]
    if pad:
        req["pad_36_to_44"] = pad
    m["calls"].append(rec)
    m["trials"][name] = {"request": req, "result": rec, "cumulative_calls": len(m["calls"]),
                         "cumulative_generations": sum(c["charged_generations"] for c in m["calls"])}
    meta_save(m)
    if st.get("status") != "completed":
        raise SystemExit(f"{name} 실패: {str(st)[:400]}")
    outs = find_b64_list(st.get("last_response"), [])
    RAW.mkdir(parents=True, exist_ok=True)
    if len(outs) < len(frames):
        raise SystemExit(f"{name}: 응답 이미지 {len(outs)}개 < 요청 {len(frames)}개")
    outs = outs[-len(frames):] if len(outs) > len(frames) else outs
    for (d, c), b in zip(frames, outs):
        (rd / f"{name}__{d}_{c}.png").write_bytes(base64.b64decode(b))
    print(f"{name}: 완료, 청구 {before - after}회 (잔여 {after}), 누적 호출 {len(m['calls'])}회, 이미지 {len(frames)}장 저장")



# ---------------------------------------------------------------- 분석: 변환·지표·레이어·시트·GIF
THR = 20  # 색이 '달라졌다'고 보는 RGB 채널 최대 차이(알파는 128 기준 이진화 후 비교)
VARIANT = 3  # 얹어 볼 다른 색 변형(보라 재킷·베이지 바지)
ZOOM = 4
# 분석 묶음: 이름 → (kind, 방향, 열 목록, 편집 시험 이름, 패딩)
GROUPS = {
    "m_south": ("m", "south", list(range(7)), "a_m_south", 0),
    "m_east": ("m", "east", list(range(7)), "a_m_east_sit", 4),
    "m_sit": ("m", "south", ["sit"], "a_m_east_sit", 0),
    "f_south": ("f", "south", list(range(7)), "a_f_coat", 4),
    "f_east": ("f", "east", list(range(7)), "a_f_coat", 4),
    "f_sit": ("f", "south", ["sit"], "a_f_sit_retry", 0),
    "f_sit_fail": ("f", "south", ["sit"], "a_f_coat", 0),  # 첫 시험의 실패 사례(뒷모습으로 뒤집힘), 비교용
}


def is_jacket(px, kind, y):
    """재킷 색 그룹이면서 눈에 보이는 밝기(v>=0.3)인 픽셀. 아주 어두운 외곽선 픽셀은 그룹 판정이 색상 우연으로 걸려 제외한다."""
    return bool(px[3]) and B.group(px, kind, y) == "jacket" and B.hsv(px)[2] >= 0.3


def window(kind, c):
    return (B.SIT_WIN_X, B.SIT_WIN_Y) if c == "sit" else (B.WIN_X, B.WIN_Y)


def to_cell(rows, c):
    """B.crop과 같은 창으로 16x32를 자르고 알파를 정리한다. 창 밖 불투명 픽셀 수도 돌려준다(원본은 항상 0)."""
    ox, oy = window(None, c)
    outside = 0
    for y, r in enumerate(rows):
        for x, px in enumerate(r):
            if px[3] >= 128 and not (ox <= x < ox + B.FRAME_W and oy <= y < oy + B.FRAME_H):
                outside += 1
    cell = [[B.clean_alpha(tuple(px)) for px in rows[y][ox:ox + B.FRAME_W]] for y in range(oy, oy + B.FRAME_H)]
    return cell, outside


def cell_orig(kind, d, c):
    return to_cell(B.read_png(src_path(kind, d, c))[2], c)[0]


def cell_edit(trial, d, c, pad):
    w, h, rows = B.read_png(RAW / f"{trial}__{d}_{c}.png")
    if c != "sit" and w > 36:
        rows = [r[pad:pad + 36] for r in rows[pad:pad + 36]]
    return to_cell(rows, c)


def differ(p, q):
    if p[3] == 0 and q[3] == 0:
        return False
    if (p[3] == 0) != (q[3] == 0):
        return True
    return max(abs(p[i] - q[i]) for i in range(3)) > THR


def metrics(orig, edit, kind):
    H, W = B.FRAME_H, B.FRAME_W
    op = [(x, y) for y in range(H) for x in range(W) if orig[y][x][3]]
    n_op = len(op)
    jack = {(x, y) for x, y in op if is_jacket(orig[y][x], kind, y)}
    near = {(x + dx, y + dy) for x, y in jack for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    jy0 = min(y for _, y in jack)
    y_max = max(y for _, y in op)
    changed = {(x, y) for y in range(H) for x in range(W) if differ(orig[y][x], edit[y][x])}
    sil = sum(1 for x, y in [(x, y) for y in range(H) for x in range(W)] if (orig[y][x][3] > 0) != (edit[y][x][3] > 0))
    head = [(x, y) for x, y in op if y < jy0]
    feet = [(x, y) for x, y in op if y >= y_max - 2]
    out_r = [(x, y) for x, y in op if (x, y) not in near]
    pct = lambda a, b: round(100 * a / b, 2) if b else 0.0
    return {
        "opaque_px": n_op, "jacket_px": len(jack), "changed_px": len(changed),
        "silhouette_xor_pct": pct(sil, n_op),
        "head_changed_pct": pct(sum(1 for p in head if p in changed), len(head)),
        "feet_changed_pct": pct(sum(1 for p in feet if p in changed), len(feet)),
        "outside_jacket_changed_pct": pct(sum(1 for p in out_r if p in changed), len(out_r)),
        "changed_in_jacket_zone_pct": pct(len(changed & near), len(changed)),
    }, changed


def extract_layer(orig, edit, changed):
    """달라진 픽셀 중 편집 결과가 불투명인 것만 레이어로. 불투명→투명으로 바뀐 픽셀(지우기)은 레이어로 표현할 수 없어 따로 센다."""
    H, W = B.FRAME_H, B.FRAME_W
    layer = [[(0, 0, 0, 0)] * W for _ in range(H)]
    erased = 0
    for x, y in changed:
        if edit[y][x][3]:
            layer[y][x] = edit[y][x]
        else:
            erased += 1
    return layer, erased


def clean_layer(orig, layer, kind):
    """레이어 정리: 상의 맨 윗줄 위(머리·얼굴 띠)에 있는 변화와 8방향 이웃이 없는 외톨이 픽셀을 지운다. (지운 개수)도 돌려준다."""
    H, W = B.FRAME_H, B.FRAME_W
    jy0 = min(y for y in range(H) for x in range(W) if orig[y][x][3] and is_jacket(orig[y][x], kind, y))
    keep = [[(0, 0, 0, 0)] * W for _ in range(H)]
    head = stray = 0
    for y in range(H):
        for x in range(W):
            if not layer[y][x][3]:
                continue
            if y < jy0:
                head += 1
                continue
            if not any(layer[y + dy][x + dx][3] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                       if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H):
                stray += 1
                continue
            keep[y][x] = layer[y][x]
    return keep, head, stray


def centroid(cell):
    pts = [(x, y) for y, r in enumerate(cell) for x, p in enumerate(r) if p[3]]
    return (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts))


def overlay(base, layer):
    return [[layer[y][x] if layer[y][x][3] else base[y][x] for x in range(B.FRAME_W)] for y in range(B.FRAME_H)]


def variant_base(orig, kind):
    return B.recolor_cell([row[:] for row in orig], kind, VARIANT)


def layer_stats(layers):
    """걷기 프레임 간 레이어 일관성: 픽셀 수 변동계수, 평균색(RGB) 프레임 간 표준편차·최대 편차."""
    cnt = [sum(1 for r in L for p in r if p[3]) for L in layers]
    means = []
    for L in layers:
        px = [p for r in L for p in r if p[3]]
        means.append([sum(p[i] for p in px) / len(px) for i in range(3)] if px else [0, 0, 0])
    mu = sum(cnt) / len(cnt)
    sd = (sum((c - mu) ** 2 for c in cnt) / len(cnt)) ** 0.5
    mc = [sum(m[i] for m in means) / len(means) for i in range(3)]
    dev = [sum(abs(m[i] - mc[i]) for i in range(3)) / 3 for m in means]
    return {"layer_px_mean": round(mu, 1), "layer_px_cv_pct": round(100 * sd / mu, 1) if mu else 0.0,
            "mean_color": [round(v) for v in mc], "mean_color_max_dev": round(max(dev), 1)}


# ---- 이미지 조립
def zoom(rows, z=ZOOM):
    return [[p for p in r for _ in range(z)] for r in rows for _ in range(z)]


def on_bg(cell, bg=(190, 190, 190, 255)):
    return [[p if p[3] else bg for p in r] for r in cell]


def checker(cell):
    a, b = (150, 205, 150, 255), (170, 220, 170, 255)
    return [[p if p[3] else (a if (x + y) % 2 == 0 else b) for x, p in enumerate(r)] for y, r in enumerate(cell)]


def hstack(panels, gap=2, gapc=(255, 255, 255, 255)):
    H = len(panels[0])
    return [sum(([*(p[y])] + [gapc] * gap for p in panels), [])[:-gap] for y in range(H)]


def vstack(blocks, gap=2, gapc=(255, 255, 255, 255)):
    out = []
    for i, b in enumerate(blocks):
        if i:
            out += [[gapc] * len(b[0]) for _ in range(gap)]
        out += b
    return out


def write_rows(path, rows):
    B.write_png(path, len(rows[0]), len(rows), rows)


def gif_write(path, frames, delay_cs=10):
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


def analyze(names):
    OUT.mkdir(parents=True, exist_ok=True)
    m = meta_load()
    report = {}
    for gname in names:
        kind, d, cols, trial, pad = GROUPS[gname]
        per, rows_img, layers_walk, gif_frames = [], [], [], []
        for c in cols:
            orig = cell_orig(kind, d, c)
            edit, outside = cell_edit(trial, d, c, pad)
            mt, changed = metrics(orig, edit, kind)
            raw_layer, erased = extract_layer(orig, edit, changed)
            layer, head_px, stray_px = clean_layer(orig, raw_layer, kind)
            (cx0, cy0), (cx1, cy1) = centroid(orig), centroid(edit)
            base = variant_base(orig, kind)
            comp = overlay(base, layer)
            left = sum(1 for y in range(B.FRAME_H) for x in range(B.FRAME_W)
                       if is_jacket(orig[y][x], kind, y) and comp[y][x] == base[y][x])
            mt.update({"frame": f"{d}/{c}", "centroid_shift_px": round(((cx1 - cx0) ** 2 + (cy1 - cy0) ** 2) ** 0.5, 2),
                       "layer_raw_px": sum(1 for r in raw_layer for p in r if p[3]), "layer_head_px_removed": head_px, "layer_stray_px_removed": stray_px, "edit_px_outside_window": outside, "erased_px": erased, "leftover_variant_jacket_px": left})
            per.append(mt)
            panels = [zoom(on_bg(orig)), zoom(on_bg(edit)), zoom(checker(raw_layer)), zoom(on_bg(comp))]
            rows_img.append(hstack(panels))
            if c != 0 and c != "sit":
                layers_walk.append(layer)
                gif_frames.append(hstack([zoom(on_bg(orig)), zoom(on_bg(edit)), zoom(on_bg(comp))]))
        write_rows(OUT / f"compare_{gname}.png", vstack(rows_img))
        if gif_frames:
            gif_write(OUT / f"walk_{gname}.gif", gif_frames)
        keys = ["silhouette_xor_pct", "centroid_shift_px", "head_changed_pct", "feet_changed_pct", "outside_jacket_changed_pct", "layer_raw_px", "layer_head_px_removed", "layer_stray_px_removed", "erased_px", "leftover_variant_jacket_px", "edit_px_outside_window"]
        summ = {k: {"mean": round(sum(p[k] for p in per) / len(per), 2), "max": max(p[k] for p in per)} for k in keys}
        rep = {"trial": trial, "frames": per, "summary": summ}
        if layers_walk:
            rep["walk_consistency"] = layer_stats(layers_walk)
            jp = [p["jacket_px"] for p in per if p["frame"].split("/")[1] != "0"]
            mu = sum(jp) / len(jp)
            rep["walk_consistency"]["orig_jacket_px_cv_pct"] = round(100 * (sum((v - mu) ** 2 for v in jp) / len(jp)) ** 0.5 / mu, 1)
        report[gname] = rep
        print(f"[{gname}] ({trial}) " + ", ".join(f"{k}={v['mean']}/{v['max']}" for k, v in summ.items()) + (f", {rep['walk_consistency']}" if layers_walk else ""))
    m.setdefault("analysis", {}).update(report)
    meta_save(m)


# ---------------------------------------------------------------- 2차 검증 분석 (round2)
# part: top(상의)·bottom(하의)·hat·bag. hat·bag은 새 물건 색(KEY)으로 편집 결과에서 물건 픽셀만 고른다(검증용 색 키).
def _hue_in(px, lo, hi, smin=0.35, vmin=0.2):
    h, s, v = B.hsv(px)
    return s >= smin and v >= vmin and (lo <= h <= hi if lo <= hi else (h >= lo or h <= hi))


KEYS = {"hat": lambda px: _hue_in(px, 340, 15, 0.45), "bag": lambda px: _hue_in(px, 90, 170, 0.3, 0.15)}  # 빨강 모자·초록 가방


def raw_edit_cell(trial, d, c):
    t = TRIALS[trial]
    w, h, rows = B.read_png(raw_dir(t) / f"{trial}__{d}_{c}.png")
    return to_cell(rows, c)


def is_part(px, kind, y, part):
    if not px[3]:
        return False
    if part == "top":
        return is_jacket(px, kind, y)
    if part == "bottom":
        return B.group(px, kind, y) == "pants" and B.hsv(px)[2] >= 0.15
    return False


def part_rows(orig, kind, part):
    H, W = B.FRAME_H, B.FRAME_W
    ys = [y for y in range(H) for x in range(W) if is_part(orig[y][x], kind, y, part)]
    return (min(ys), max(ys)) if ys else (0, 0)


def layer_A(orig, edit, kind, part):
    """방식 A: 원본과 달라진 불투명 픽셀만(+ 정리)."""
    H, W = B.FRAME_H, B.FRAME_W
    changed = {(x, y) for y in range(H) for x in range(W) if differ(orig[y][x], edit[y][x])}
    layer = [[(0, 0, 0, 0)] * W for _ in range(H)]
    key = KEYS.get(part)
    for x, y in changed:
        if edit[y][x][3] and (key is None or key(edit[y][x])):
            layer[y][x] = edit[y][x]
    return layer


def layer_B(orig, edit, kind, part):
    """방식 B: 부위 구역(원본 재킷/바지 색 영역의 행별 가로 범위 ±1) 안의 편집 결과 불투명 픽셀 전체 + A(구역 밖으로 번진 변화).
    단 구역 안이어도 '편집==원본이고 원본이 다른 부위(머리·재킷·바지)의 재채색 대상 색'인 픽셀은 제외(변형에서 그 부위 색이 살도록)."""
    H, W = B.FRAME_H, B.FRAME_W
    layer = layer_A(orig, edit, kind, part)
    if part not in ("top", "bottom"):
        return layer
    y0, y1 = part_rows(orig, kind, part)
    other = {"top": ("pants", "hair"), "bottom": ("jacket", "hair")}[part]
    for y in range(y0, y1 + 1):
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
    return layer


def clean2(orig, layer, kind, part):
    """정리: 부위 시작 행 -1 위 제거(머리·얼굴 잡음) + 외톨이 제거. hat·bag은 띠 제한 없이 외톨이만."""
    H, W = B.FRAME_H, B.FRAME_W
    if part in ("top", "bottom"):
        y0, _ = part_rows(orig, kind, part)
        y0 -= 1 if part == "bottom" else 0
    else:
        y0 = 0
    keep = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if not layer[y][x][3] or y < y0:
                continue
            if not any(layer[y + dy][x + dx][3] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                       if (dx or dy) and 0 <= x + dx < W and 0 <= y + dy < H):
                continue
            keep[y][x] = layer[y][x]
    return keep


def px_count(L):
    return sum(1 for r in L for p in r if p[3])


G2 = {
    # 이름: (kind, 방향, 열, 시험, 부위)
    "m_west": ("m", "west", list(range(7)), "r2_m_wn", "top"),
    "m_north": ("m", "north", list(range(7)), "r2_m_wn", "top"),
    "f_skirt_south": ("f", "south", list(range(7)), "r2_f_skirt", "bottom"),
    "f_skirt_east": ("f", "east", list(range(7)), "r2_f_skirt", "bottom"),
    "m_cap_south": ("m", "south", list(range(7)), "r2_m_cap", "hat"),
    "m_bag_east": ("m", "east", list(range(7)), "r2_m_bag", "bag"),
    "m_bag_north": ("m", "north", list(range(7)), "r2_m_bag", "bag"),
    "m_cap_east": ("m", "east", list(range(7)), "r2_m_cap", "hat"),
}


def analyze2(names):
    m = meta_load()
    rep = {}
    for g in names:
        kind, d, cols, trial, part = G2[g]
        rows_img, gif, per = [], [], []
        for c in cols:
            orig = cell_orig(kind, d, c)
            edit, outside = raw_edit_cell(trial, d, c)
            raw_l = layer_A(orig, edit, kind, part)
            lay = clean2(orig, raw_l, kind, part)
            layB = clean2(orig, layer_B(orig, edit, kind, part), kind, part)
            base = variant_base(orig, kind)
            comp = overlay(base, lay)
            (cx0, cy0), (cx1, cy1) = centroid(orig), centroid(edit)
            sil = sum(1 for y in range(B.FRAME_H) for x in range(B.FRAME_W) if (orig[y][x][3] > 0) != (edit[y][x][3] > 0))
            per.append({"frame": f"{d}/{c}", "silhouette_xor_pct": round(100 * sil / px_count(orig), 2), "centroid_shift_px": round(((cx1 - cx0) ** 2 + (cy1 - cy0) ** 2) ** 0.5, 2),
                        "layerA_px": px_count(lay), "layerB_px": px_count(layB), "edit_px_outside_window": outside})
            rows_img.append(hstack([zoom(on_bg(orig)), zoom(on_bg(edit)), zoom(checker(lay)), zoom(on_bg(comp))]))
            if c != 0:
                gif.append(hstack([zoom(on_bg(orig)), zoom(on_bg(edit)), zoom(on_bg(comp))]))
        write_rows(OUT / f"compare_round2_{g}.png", vstack(rows_img))
        if gif:
            gif_write(OUT / f"walk_round2_{g}.gif", gif)
        keys = ["silhouette_xor_pct", "centroid_shift_px", "layerA_px", "layerB_px", "edit_px_outside_window"]
        summ = {k: {"mean": round(sum(p[k] for p in per) / len(per), 2), "max": max(p[k] for p in per)} for k in keys}
        rep[g] = {"trial": trial, "frames": per, "summary": summ}
        print(f"[{g}] " + ", ".join(f"{k}={v['mean']}/{v['max']}" for k, v in summ.items()))
    m.setdefault("analysis_round2", {}).update(rep)
    meta_save(m)


# ---- 2차 (b) 방식: 작은 물건 그림을 직접 생성(create-image-pixen, 동기/백그라운드 잡) — 비용은 잔액 전후 실측
def gen(name, item, direction, size=16, seed=1, extra=""):
    m = meta_load()
    r2 = sum(c["charged_generations"] for c in m["calls"] if c.get("sub") == "round2")
    if r2 + 10 > R2_BUDGET_GEN:
        raise SystemExit(f"2차 상한 {R2_BUDGET_GEN}회 초과 예정(지금 {r2}): 중단")
    body = {"description": item + extra, "image_size": {"width": size, "height": size}, "no_background": True, "seed": seed,
            "outline": "single color black outline", "detail": "medium detail", "view": os.environ.get("VIEW", "side"), "direction": direction}
    before = balance()
    job = call("POST", "/create-image-pixen", body)
    jid = job.get("background_job_id")
    st = {}
    if jid:
        for _ in range(60):
            time.sleep(4)
            st = call("GET", f"/background-jobs/{jid}")
            if st.get("status") in ("completed", "failed"):
                break
    else:
        st = {"status": "completed", "last_response": job}
    after = balance()
    rd = OUT / "round2"
    rd.mkdir(parents=True, exist_ok=True)
    rec = {"trial": name, "sub": "round2", "endpoint": "/v2/create-image-pixen", "status": st.get("status"), "balance_before": before,
           "balance_after": after, "charged_generations": before - after, "usage": (st.get("last_response") or {}).get("usage")}
    m["calls"].append(rec)
    m["trials"][name] = {"request": body, "result": rec}
    meta_save(m)
    outs = find_b64_list(st.get("last_response"), [])
    if not outs:
        raise SystemExit(f"{name}: 응답 이미지 없음 {str(st)[:300]}")
    (rd / f"{name}.png").write_bytes(base64.b64decode(outs[-1]))
    print(f"{name}: 청구 {before - after}회 (잔여 {after})")


# ---- 2차 (b) 방식: 방향별 작은 그림을 프레임마다 머리 꼭대기에 얹기(자동 위치 계산)
def sprite_cell(path, scale=1.0):
    w, h, rows = B.read_png(path)
    rows = [[B.clean_alpha(tuple(p)) for p in r] for r in rows]
    ys = [y for y in range(h) for x in range(w) if rows[y][x][3]]
    xs = [x for y in range(h) for x in range(w) if rows[y][x][3]]
    crop_ = [r[min(xs):max(xs) + 1] for r in rows[min(ys):max(ys) + 1]]
    if scale != 1.0:  # 최근접 표본 축소(검증용; 본 제작에서는 작은 캔버스에서 바로 만들거나 손으로 다듬는다)
        nh, nw = max(1, round(len(crop_) * scale)), max(1, round(len(crop_[0]) * scale))
        crop_ = [[crop_[min(len(crop_) - 1, int((y + 0.5) / scale))][min(len(crop_[0]) - 1, int((x + 0.5) / scale))] for x in range(nw)] for y in range(nh)]
    return crop_


def head_anchor(orig, band=6):
    """머리 꼭대기 y와, 그 위쪽 band행 불투명 픽셀의 가로 중심(실수)."""
    pts = [(x, y) for y in range(B.FRAME_H) for x in range(B.FRAME_W) if orig[y][x][3]]
    top = min(y for _, y in pts)
    xs = [x for x, y in pts if y < top + band]
    return top, (min(xs) + max(xs)) / 2


def paste_sprite(cell, spr, xc, y_bottom, dx=0, scale=1):
    """스프라이트 맨 아래 줄을 y_bottom에 두고 가로 중심을 xc(+dx)에 맞춰 얹는다(셀 밖은 잘라냄). 반환: (새 셀, 잘린 픽셀 수)."""
    out = [r[:] for r in cell]
    h, w = len(spr), len(spr[0])
    x0 = int(round(xc - w / 2 + 0.0001)) + dx
    y0 = y_bottom - h + 1
    clipped = 0
    for y in range(h):
        for x in range(w):
            if not spr[y][x][3]:
                continue
            X, Y = x0 + x, y0 + y
            if 0 <= X < B.FRAME_W and 0 <= Y < B.FRAME_H:
                out[Y][X] = spr[y][x]
            else:
                clipped += 1
    return out, clipped


def place_sheet(item, sprites, offs, outname, kinds=("m", "f"), variants=(0,), z=3, scale=1.0):
    """4방향 × 7프레임 시트. sprites: 방향→png 경로, offs: 방향→(머리 꼭대기 아래로 몇 행에 스프라이트 맨 아래줄, dx)."""
    sp = {d: sprite_cell(pth, scale) for d, pth in sprites.items()}
    stats = {}
    blocks = []
    for kind in kinds:
        for v in variants:
            rows = []
            for d in B.DIRS:
                cells, clip = [], 0
                for c in range(7):
                    orig = cell_orig(kind, d, c)
                    base = B.recolor_cell([r[:] for r in orig], kind, v)
                    top, xc = head_anchor(orig)
                    off, dx = offs[d]
                    comp, cl = paste_sprite(base, sp[d], xc, top + off, dx)
                    clip += cl
                    cells.append(zoom(on_bg(comp), z))
                rows.append(hstack(cells, gap=1))
                stats[f"{kind}{v}/{d}"] = clip
            blocks.append(vstack(rows, gap=1))
    write_rows(OUT / outname, hstack(blocks, gap=6, gapc=(255, 255, 255, 255)))
    return stats


def shift_layer(layer, dx, dy):
    H, W = B.FRAME_H, B.FRAME_W
    out = [[(0, 0, 0, 0)] * W for _ in range(H)]
    clipped = 0
    for y in range(H):
        for x in range(W):
            if layer[y][x][3]:
                X, Y = x + dx, y + dy
                if 0 <= X < W and 0 <= Y < H:
                    out[Y][X] = layer[y][x]
                else:
                    clipped += 1
    return out, clipped


def cross_gender_sheet(trial, part, outname, dirs=("south", "east"), z=3):
    """(a) 방식으로 남자 몸에서 뗀 모자·가방 레이어를 여자 프레임에 머리 꼭대기 기준으로 옮겨 얹어 본다(남녀 공용 가능성)."""
    rows = []
    for d in dirs:
        for kind in ("m", "f"):
            cells = []
            for c in range(7):
                om = cell_orig("m", d, c)
                lay = clean2(om, layer_A(om, raw_edit_cell(trial, d, c)[0], "m", part), "m", part)
                of = cell_orig(kind, d, c)
                if kind == "f":
                    (tm, xm), (tf, xf) = head_anchor(om), head_anchor(of)
                    lay, _ = shift_layer(lay, int(round(xf - xm)), tf - tm)
                base = B.recolor_cell([r[:] for r in of], kind, 2)
                cells.append(zoom(on_bg(overlay(base, lay)), z))
            rows.append(hstack(cells, gap=1))
    write_rows(OUT / outname, vstack(rows, gap=1))


def idle_layer(trial, part, d):
    om = cell_orig("m", d, 0)
    return om, clean2(om, layer_A(om, raw_edit_cell(trial, d, 0)[0], "m", part), "m", part)


def hybrid_layer(trial, part, kind, d, c):
    """방식 (c): (a)로 대기 프레임 1장에서 뗀 모자·가방 레이어를, 프레임마다 머리 꼭대기 위치 차이만큼 옮겨 얹는다."""
    om, lay0 = idle_layer(trial, part, d)
    t0, x0 = head_anchor(om)
    of = cell_orig(kind, d, c)
    t1, x1 = head_anchor(of)
    return shift_layer(lay0, int(round(x1 - x0)), t1 - t0)[0]


def hybrid_sheet(trial, part, outname, variants=(0, 2), z=3):
    """4방향 × 7프레임(남·여, 변형 여러 개) 시트 + 남자 south·east 걷기에서 (a) 실제 레이어와의 불일치 픽셀 수."""
    blocks, mism = [], {}
    for kind in ("m", "f"):
        for v in variants:
            rows = []
            for d in B.DIRS:
                cells = []
                for c in range(7):
                    of = cell_orig(kind, d, c)
                    lay = hybrid_layer(trial, part, kind, d, c)
                    cells.append(zoom(on_bg(overlay(B.recolor_cell([r[:] for r in of], kind, v), lay)), z))
                    if kind == "m" and v == variants[0] and (raw_dir(TRIALS[trial]) / f"{trial}__{d}_{c}.png").exists() and c != 0:
                        real = clean2(of, layer_A(of, raw_edit_cell(trial, d, c)[0], "m", part), "m", part)
                        mism.setdefault(d, []).append(sum(1 for y in range(B.FRAME_H) for x in range(B.FRAME_W) if (real[y][x][3] > 0) != (lay[y][x][3] > 0) or (real[y][x][3] and real[y][x] != lay[y][x])))
                rows.append(hstack(cells, gap=1))
            blocks.append(vstack(rows, gap=1))
    write_rows(OUT / outname, hstack(blocks, gap=6))
    return {d: {"mean_mismatch_px": round(sum(v) / len(v), 1), "max": max(v), "layer_px": px_count(clean2(cell_orig('m', d, 0), layer_A(cell_orig('m', d, 0), raw_edit_cell(trial, d, 0)[0], 'm', part), 'm', part))} for d, v in mism.items()}


def any_edit_cell(trial, d, c):
    t = TRIALS[trial]
    if t.get("sub"):
        return raw_edit_cell(trial, d, c)[0]
    return cell_edit(trial, d, c, t.get("pad", 0) if c != "sit" else 0)[0]


METHOD_CASES = {
    # 이름: (kind, 시험, 부위, [(방향, 열)...])
    "m_suit": ("m", ["a_m_south", "a_m_east_sit"], "top", [("south", 0), ("south", 3), ("east", 1), ("east", 4)]),
    "f_coat": ("f", ["a_f_coat"], "top", [("south", 0), ("south", 3), ("east", 1), ("east", 4)]),
    "f_skirt": ("f", ["r2_f_skirt"], "bottom", [("south", 0), ("south", 2), ("east", 1), ("east", 3)]),
    # 합성 시험(크레딧 0): 새 바지 색이 원본 청바지와 거의 같은 경우(RGB 차이 ≤ THR) — A는 레이어가 비고 B만 잡는다
    "m_slacks_synth": ("m", None, "bottom", [("south", 0), ("south", 3), ("east", 1), ("east", 4)]),
}


def synth_same_color(orig, kind):
    """원본에서 바지 색 픽셀만 R,G를 +8씩 옮긴 합성 '편집' 결과(THR=20 이내라 A 방식은 변화로 보지 않음)."""
    out = [r[:] for r in orig]
    for y in range(B.FRAME_H):
        for x in range(B.FRAME_W):
            if is_part(orig[y][x], kind, y, "bottom"):
                r, g, b, a = orig[y][x]
                out[y][x] = (min(255, r + 8), min(255, g + 8), b, a)
    return out


def method_sheet(case, z=3):
    """변형 0~7 × (프레임별 [A 달라진 픽셀만 | B 부위 구역 마스크]) 시트. 변형마다 원본 재채색 위에 레이어를 얹는다. 반환: 방식별 변형당 A≠B 픽셀 수."""
    kind, trials, part, frames = METHOD_CASES[case]
    rows, diffs = [], {v: 0 for v in range(8)}
    for v in range(8):
        cells = []
        for d, c in frames:
            orig = cell_orig(kind, d, c)
            if trials is None:
                edit = synth_same_color(orig, kind)
            else:
                trial = next(t for t in trials if (raw_dir(TRIALS[t]) / f"{t}__{d}_{c}.png").exists())
                edit = any_edit_cell(trial, d, c)
            lA = clean2(orig, layer_A(orig, edit, kind, part), kind, part)
            lB = clean2(orig, layer_B(orig, edit, kind, part), kind, part)
            base = B.recolor_cell([r[:] for r in orig], kind, v)
            cA, cB = overlay(base, lA), overlay(base, lB)
            diffs[v] += sum(1 for y in range(B.FRAME_H) for x in range(B.FRAME_W) if cA[y][x] != cB[y][x])
            cells += [zoom(on_bg(cA), z), zoom(on_bg(cB), z)]
            if v == 0:
                pass
        rows.append(hstack(cells, gap=1))
    # 맨 위 행: 편집 결과 원본(정답 참고) — 열마다 A·B 자리에 같은 편집 결과를 두 번 둔다
    ref = []
    for d, c in frames:
        if trials is None:
            e = zoom(on_bg(synth_same_color(cell_orig(kind, d, c), kind)), z)
        else:
            trial = next(t for t in trials if (raw_dir(TRIALS[t]) / f"{t}__{d}_{c}.png").exists())
            e = zoom(on_bg(any_edit_cell(trial, d, c)), z)
        ref += [e, e]
    write_rows(OUT / f"compare_round2_method_{case}.png", vstack([hstack(ref, gap=1)] + rows, gap=3))
    return diffs


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["balance"]:
        print(balance())
    elif len(a) >= 2 and a[0] == "analyze":
        analyze(a[1:] if a[1:] != ["all"] else list(GROUPS))
    elif len(a) >= 2 and a[0] == "analyze2":
        analyze2(a[1:] if a[1:] != ["all"] else list(G2))
    elif a[:1] == ["gen"]:
        gen(a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 16, int(a[5]) if len(a) > 5 else 1, a[6] if len(a) > 6 else "")
    elif len(a) == 2 and a[0] == "run":
        run(a[1])
    else:
        raise SystemExit(__doc__)

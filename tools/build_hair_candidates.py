#!/usr/bin/env python3
"""헤어스타일 후보(T85, ADR-169-6) 조립·확인 시트 도구. 결정적, 크레딧 0. 게임 코드·client/public/assets는 읽기만 하고 쓰지 않는다.

입력: tools/third_party/hair_candidates/<스타일>/raw/*.png (build_hair_pixellab.py가 받은 대기 4방향 + 앉기 편집 원본),
      client/public/assets/characters/{m,f}_{0..7}.png·_sit.png (원본 몸, 읽기만), client/public/assets/wardrobe/hat/*.png (모자 레이어, 읽기만).
방식(머리 영역만 바꾸기): 각 프레임에서 '머리 구역'(맨 위 ~ 스타일별 아래 한계 행)만 편집 결과로 바꾼다.
  - 편집의 머리카락 픽셀(기본 머리 팔레트로 가장 가까운 색에 맞춤) → 그대로 얹음
  - 편집과 원본이 둘 다 '머리카락이 아닌 불투명' 픽셀(얼굴·피부·눈·입) → 원본 픽셀 유지(얼굴·몸은 원본)
  - 그 밖(원본 머리카락이 지워진 자리, 새 외곽선, 드러난 이마) → 편집 픽셀
  걷기 프레임은 편집한 대기 머리를 프레임별 머리 위치(꼭대기 행·가로 중심)로 옮겨 쓴다(모자 하이브리드와 같은 방식).
머리색 8종: 몸 변형 0~7(character 시트)의 같은 프레임 위에 얹고, 머리카락 픽셀만 build_character_pixellab.recolor(VARIANTS의 머리 항목)로 칠한다(= 색 대응표).
앉은 뒷모습 _sit_n: build_office_sit_back.sit_back과 같은 규칙(북쪽 대기 프레임 위쪽 21줄을 6줄 내림).
출력: tools/third_party/hair_candidates/out/<스타일>/{m|f}_{0..7}.png(112x128)·_sit.png·_sit_n.png (16x32), hair_color_table.json, 확인 시트 preview/*.png

실행: python3 tools/build_hair_candidates.py build      후보 시트 조립 + 색 대응표 (+ 모자용 변형 pony·bun `<스타일>_hat`, T86)
      python3 tools/build_hair_candidates.py publish    out/의 스타일 폴더를 client/public/assets/characters/로 복사(T86, 게임 에셋)
      python3 tools/build_hair_candidates.py preview    확인 시트
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_character_pixellab as B  # noqa: E402
import build_hair_pixellab as H  # noqa: E402
import build_wardrobe_pixellab as W  # noqa: E402

CHARS = ROOT / "client" / "public" / "assets" / "characters"
HATS = ROOT / "client" / "public" / "assets" / "wardrobe" / "hat"
OUT = H.HAIR / "out"
PREVIEW = H.HAIR / "preview"
DIRS, COLS, FW, FH = B.DIRS, B.COLS, B.FRAME_W, B.FRAME_H
EMPTY = (0, 0, 0, 0)
SHIFT, KEEP = 6, 21  # build_office_sit_back와 같은 값

# 스타일별 '머리 구역' 아래 한계 행(포함). 긴 머리·꼬리는 어깨 아래까지 내려간다
ZONE = {"hair_buzz": 15, "hair_side": 15, "hair_curly": 16, "hair_pony": 26, "hair_long": 27, "hair_bun": 26, "hair_hippie": 26}  # 여자는 원래 머리(어깨 아래 ~24행)가 지워질 수 있어 넉넉히
SIT_DY = 7  # 앉으면 머리 꼭대기가 3행 → 10행(구역도 같이 내림)
STYLE_NAME = {"hair_buzz": "스포츠머리", "hair_side": "가르마 머리", "hair_curly": "곱슬 펌", "hair_pony": "포니테일",
              "hair_long": "긴 생머리", "hair_bun": "똥머리", "hair_hippie": "히피펌"}
HAIR_PAL = {"m": [(35, 29, 31), (44, 38, 41), (30, 25, 27), (91, 84, 87), (56, 51, 53), (73, 66, 70), (110, 99, 111), (74, 60, 59), (61, 56, 62), (108, 105, 97), (100, 86, 92)],
            "f": [(60, 35, 30), (42, 24, 20), (106, 77, 71), (90, 58, 51), (123, 89, 85), (86, 51, 41), (120, 67, 58)]}
HAIR_PAL_MAIN = {"m": HAIR_PAL["m"][:7], "f": HAIR_PAL["f"]}  # 편집 결과를 맞출 색(드문 색 제외)


# ---------------------------------------------------------------- 셀 읽기
def sheet_cells(path):
    w, h, rows = B.read_png(path)
    return {(d, c): [[tuple(p) for p in r[c * FW:(c + 1) * FW]] for r in rows[ri * FH:(ri + 1) * FH]] for ri, d in enumerate(DIRS) for c in range(COLS)}


def body(kind, v):
    """몸 변형 v의 {(방향, 열): 셀, 'sit': 셀}. client/public/assets는 읽기만."""
    cells = sheet_cells(CHARS / f"{kind}_{v}.png")
    cells["sit"] = [[tuple(p) for p in r] for r in B.read_png(CHARS / f"{kind}_{v}_sit.png")[2]]
    return cells


def is_hair(px, kind, y):
    """머리카락 픽셀 판정(편집·원본 공통). 여자는 긴 머리를 위해 행 제한(24)을 풀고 27로."""
    if not px[3]:
        return False
    h, s, v = B.hsv(px)
    if kind == "f":
        return (h <= 25 or h >= 350) and 0.15 <= s <= 0.65 and 0.12 <= v <= 0.5 and y <= 27
    return s < 0.25 and 0.115 <= v <= 0.45


def snap(px, kind):
    pal = HAIR_PAL_MAIN[kind]
    best = min(pal, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, px[:3])))
    return best + (255,)


def base_skin(kind):
    """기본 몸 정면 얼굴(6~13행)에서 가장 많은 피부색."""
    import collections
    cell = body(kind, 0)[("south", 0)]
    cnt = collections.Counter(cell[y][x] for y in range(6, 14) for x in range(FW) if cell[y][x][3] and _skin(cell[y][x]))
    return cnt.most_common(1)[0][0]


def _skin(px):
    h, s, v = B.hsv(px)
    return px[3] > 0 and (h <= 30 or h >= 350) and 0.08 <= s <= 0.6 and v >= 0.6


def clean_edit_head(cell, kind, sit):
    """편집 머리 구역(~15행, 앉기는 +7)의 잡티 정리: 피부색 → 원본 피부색, 머리 위쪽의 어정쩡한 색(갈색·분홍 하이라이트) → 머리카락 팔레트 색,
    머리 아래쪽의 어정쩡한 색 → 피부색. 외곽선(어두움)·머리카락 판정 픽셀은 그대로(머리카락은 snap)."""
    skin = base_skin(kind)
    top = min((y for y in range(FH) for x in range(FW) if cell[y][x][3]), default=0)
    lim = 15 + (SIT_DY if sit else 0)
    for y in range(min(FH, lim + 1)):
        for x in range(FW):
            px = cell[y][x]
            if not px[3] or is_hair(px, kind, y):
                continue
            v = B.hsv(px)[2]
            if v < 0.15:
                continue
            if _skin(px):
                cell[y][x] = skin
            elif y < top + 5:
                cell[y][x] = snap(px, kind)
            else:
                cell[y][x] = skin
    return cell


def edit_cell(key, d, c):
    """편집 응답(44x44) → 16x32 셀(기본 몸과 같은 창). 반환: (셀, 창 밖 픽셀 수)."""
    kind = H.STYLES[key]["kind"]
    rows = B.read_png(H.raw_file(key, d, c))[2]
    if c != "sit":
        rows = [r[W.PAD:W.PAD + 36] for r in rows[W.PAD:W.PAD + 36]]
    cell, outside = W.to_cell(rows, c)
    for y in range(FH):
        for x in range(FW):
            if is_hair(cell[y][x], kind, y):
                cell[y][x] = snap(cell[y][x], kind)
    return clean_edit_head(cell, kind, c == "sit"), outside


def anchor(cell):
    return W.head_anchor(cell)


def shift(cell, dx, dy):
    out = [[EMPTY] * FW for _ in range(FH)]
    clipped = 0
    for y in range(FH):
        for x in range(FW):
            if cell[y][x][3]:
                X, Y = x + dx, y + dy
                if 0 <= X < FW and 0 <= Y < FH:
                    out[Y][X] = cell[y][x]
                else:
                    clipped += 1
    return out, clipped


# ---------------------------------------------------------------- 머리 바꾸기
def swap_head(kind, key, ob, ov, e, v, sit=False):
    """ob: 기본 몸(변형 0) 셀, ov: 변형 v 몸 셀, e: 이 프레임 위치로 옮긴 편집 셀. 반환: 새 셀.
    규칙(머리 구역 안): ① 편집 머리카락 → 얹음 ② 원본 머리카락이 있던 자리 → 편집 픽셀(드러난 이마·투명) ③ 원본의 어두운 외곽선(머리 높이)인데 편집이 투명이면 지움
    ④ 원본이 투명하고 편집이 불투명(새 외곽선·피부) → 편집 ⑤ 나머지(얼굴·몸·옷) → 원본 유지."""
    zmax = ZONE[key] + (SIT_DY if sit else 0)
    head_end = 15 + (SIT_DY if sit else 0)
    jacket, pants, hair = B.VARIANTS[v]
    out = [row[:] for row in ov]
    etop = min((y for y in range(FH) for x in range(FW) if e[y][x][3]), default=0)
    skin_px = base_skin(kind)
    for y in range(0, min(FH, zmax + 1)):
        for x in range(FW):
            o, ed = ob[y][x], e[y][x]
            if is_hair(ed, kind, y):
                out[y][x] = B.recolor(ed, hair, "hair") if hair else ed
                continue
            keep = o[3] and not is_hair(o, kind, y)
            if keep and B.hsv(o)[2] < 0.15 and not ed[3] and (y <= head_end or any(
                    ob[Y][X][3] and is_hair(ob[Y][X], kind, Y) for X in range(max(0, x - 1), min(FW, x + 2)) for Y in range(max(0, y - 1), min(FH, y + 2)))):
                keep = False  # ③ 머리 높이(또는 원본 머리카락에 닿은) 외곽선 중 편집에서 사라진 것
            if keep and ed == skin_px and o != skin_px and y < etop + 6 and (B.hsv(o)[2] >= 0.15 or y < etop + 4):
                keep = False  # ⑥ 원래 앞머리 그림자였던 이마 쪽 갈색·분홍 잡티·외곽선 점은, 편집이 맨 이마(피부)면 새 머리 앞에서 어색해 편집(피부)으로
            if keep:
                continue  # ⑤ 원본 유지(out은 이미 변형 v 몸)
            px = ed
            if px[3]:
                g = B.group(px, kind, y)
                if g in ("jacket", "pants"):
                    px = B.recolor(px, {"jacket": jacket, "pants": pants}[g], g)
            out[y][x] = px
    return out


def build_style(key):
    kind = H.STYLES[key]["kind"]
    base = body(kind, 0)
    edits = {(d, 0): edit_cell(key, d, 0) for d in DIRS}
    edits["sit"] = edit_cell(key, "south", "sit")
    stats = {"edit_px_outside_window": sum(o for _, o in edits.values()), "shift_clipped_px": 0}
    res = {}
    for v in range(8):
        bv = body(kind, v)
        cells = {}
        for d in DIRS:
            e0 = edits[(d, 0)][0]
            t0, x0 = anchor(base[(d, 0)])
            for c in range(COLS):
                t1, x1 = anchor(base[(d, c)])
                e, cl = shift(e0, int(round(x1 - x0)), t1 - t0)
                if v == 0:
                    stats["shift_clipped_px"] += cl
                cells[(d, c)] = swap_head(kind, key, base[(d, c)], bv[(d, c)], e, v)
        cells["sit"] = swap_head(kind, key, base["sit"], bv["sit"], edits["sit"][0], v, sit=True)
        res[v] = cells
    return res, stats


def sheet_rows(cells):
    rows = [[] for _ in range(FH * len(DIRS))]
    for r, d in enumerate(DIRS):
        for c in range(COLS):
            for y in range(FH):
                rows[r * FH + y] += cells[(d, c)][y]
    return rows


def sit_back(cells):
    f = cells[("north", 0)]
    out = [[EMPTY] * FW for _ in range(FH)]
    for y in range(KEEP):
        out[y + SHIFT] = list(f[y])
    return out


def top_row(cell):
    return min((y for y in range(FH) for x in range(FW) if cell[y][x][3]), default=FH)


def rise_of(key, kind, res0):
    """머리가 원본 머리보다 위로 솟은 높이(행). 대기 4방향·앉기 중 최댓값 → 모자 높이 보정 후보."""
    base = body(kind, 0)
    r = {}
    for d in DIRS:
        r[d] = top_row(base[(d, 0)]) - top_row(res0[(d, 0)])
    r["sit"] = top_row(base["sit"]) - top_row(res0["sit"])
    return r


def color_table():
    """기본 머리 팔레트 색 → 머리색 변형 1~7 색(= build_character_pixellab.recolor 결과). 원본 시트와 일치하는지 검증한다."""
    t = {}
    for kind in "mf":
        t[kind] = {}
        for c in HAIR_PAL[kind]:
            px = c + (255,)
            t[kind]["#%02x%02x%02x" % c] = ["#%02x%02x%02x" % B.recolor(px, B.VARIANTS[v][2], "hair")[:3] if B.VARIANTS[v][2] else "#%02x%02x%02x" % c for v in range(8)]
        # 실제 시트(m_0 → m_v)와 비교
        b0 = B.read_png(CHARS / f"{kind}_0.png")[2]
        for v in range(1, 8):
            bv = B.read_png(CHARS / f"{kind}_{v}.png")[2]
            for y in range(len(b0)):
                for x in range(len(b0[0])):
                    p = b0[y][x]
                    if p[3] and B.group(p, kind, y % FH) == "hair" and "#%02x%02x%02x" % p[:3] in t[kind]:
                        want = t[kind]["#%02x%02x%02x" % p[:3]][v]
                        assert "#%02x%02x%02x" % bv[y][x][:3] == want, (kind, v, p, bv[y][x])
    return t


# 모자를 쓰면 기본 머리 꼭대기 위로 솟은 매듭을 지운 변형(T86, ADR-169-7 C안, ADR-171): 폴더 이름 = <스타일>_hat
CLIP_STYLES = ("hair_pony", "hair_bun")
HAT_SUFFIX = "_hat"


def clip_top(cell, top):
    """cell의 top행 위(0 ~ top-1)를 비운다."""
    return [[EMPTY] * FW if y < top else list(row) for y, row in enumerate(cell)]


def clipped_variant(kind, res):
    """스타일 결과 res{v: {(방향, 열)|'sit'}} → 기본 몸(변형 0)의 같은 프레임 꼭대기 행 위를 지운 것. 앉은 뒷모습은 res에서 만든 sit_back 기준."""
    base = body(kind, 0)
    base_sit_n = [[tuple(p) for p in r] for r in B.read_png(CHARS / f"{kind}_0_sit_n.png")[2]]
    out = {}
    for v, cells in res.items():
        c = {k: clip_top(cells[k], top_row(base[k])) for k in cells if k != "sit"}
        c["sit"] = clip_top(cells["sit"], top_row(base["sit"]))
        c["sit_n"] = clip_top(sit_back(cells), top_row(base_sit_n))
        out[v] = c
    return out


def write_style(folder, kind, res):
    for v, cells in res.items():
        B.write_png(OUT / folder / f"{kind}_{v}.png", FW * COLS, FH * len(DIRS), sheet_rows(cells))
        B.write_png(OUT / folder / f"{kind}_{v}_sit.png", FW, FH, cells["sit"])
        B.write_png(OUT / folder / f"{kind}_{v}_sit_n.png", FW, FH, cells["sit_n"] if "sit_n" in cells else sit_back(cells))


def build():
    report = {}
    for key in H.STYLES:
        kind = H.STYLES[key]["kind"]
        res, stats = build_style(key)
        write_style(key, kind, res)
        if key in CLIP_STYLES:
            write_style(key + HAT_SUFFIX, kind, clipped_variant(kind, res))
        stats["rise"] = rise_of(key, kind, res[0])
        report[key] = stats
        print(key, stats)
    (OUT / "hair_color_table.json").write_text(json.dumps(color_table(), indent=1, ensure_ascii=False))
    (OUT / "build_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print("완료:", OUT)


# ---------------------------------------------------------------- 확인 시트(PIL, 결정적)
try:  # 확인 시트(preview)에만 필요하다. build·publish는 Pillow 없이도 돈다(서버 테스트의 바이트 재현)
    from PIL import Image, ImageDraw  # noqa: E402
except ImportError:  # pragma: no cover
    Image = ImageDraw = None

BG = (190, 190, 190, 255)
PLAZA_A, PLAZA_B = (178, 174, 166, 255), (170, 166, 158, 255)


def load(kind, key, v=0):
    """스타일 key(None = 기본 머리)의 {(방향, 열)|'sit'|'sit_n': PIL 이미지(16x32)}."""
    if key is None:
        sheet, sit = Image.open(CHARS / f"{kind}_{v}.png"), Image.open(CHARS / f"{kind}_{v}_sit.png")
        sitn = Image.open(CHARS / f"{kind}_{v}_sit_n.png")
    else:
        sheet, sit, sitn = (Image.open(OUT / key / f"{kind}_{v}{s}.png") for s in ("", "_sit", "_sit_n"))
    fr = {(d, c): sheet.convert("RGBA").crop((c * FW, r * FH, (c + 1) * FW, (r + 1) * FH)) for r, d in enumerate(DIRS) for c in range(COLS)}
    fr["sit"], fr["sit_n"] = sit.convert("RGBA"), sitn.convert("RGBA")
    return fr


def paste(canvas, im, x, y, z, bg=None):
    im = im.resize((im.width * z, im.height * z), Image.NEAREST)
    canvas.alpha_composite(im, (x, y))


def _font():
    from PIL import ImageFont
    for f in ("/System/Library/Fonts/Supplemental/AppleGothic.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc"):
        if Path(f).exists():
            return ImageFont.truetype(f, 13)
    return ImageFont.load_default()


def label(canvas, text, x, y, fill=(20, 20, 20, 255)):
    ImageDraw.Draw(canvas).text((x, y), text, fill=fill, font=_font())


def kind_of(key):
    return H.STYLES[key]["kind"]


def preview_style(key):
    """스타일 한 장: 4방향 x (대기 + 걷기 6) 4배 + 앉기·뒷앉기. 맨 위 줄에 기본 머리 같은 프레임 비교는 생략(한 장 비교 시트에 있음)."""
    kind = kind_of(key)
    fr = load(kind, key)
    z = 4
    W_ = FW * z * COLS + 8 * (COLS + 1) + FW * z * 2 + 40
    H_ = FH * z * 4 + 8 * 5 + 20
    cv = Image.new("RGBA", (W_, H_), BG)
    label(cv, f"{key} ({STYLE_NAME[key]}) {kind}_0", 8, 4)
    for r, d in enumerate(DIRS):
        for c in range(COLS):
            paste(cv, fr[(d, c)], 8 + c * (FW * z + 8), 20 + r * (FH * z + 8), z)
    x0 = 8 + COLS * (FW * z + 8) + 8
    paste(cv, fr["sit"], x0, 20, z)
    paste(cv, fr["sit_n"], x0 + FW * z + 8, 20, z)
    return cv


def preview_compare():
    """7종 + 기본 한 장: 행 = 스타일(남 기본+3, 여 기본+4), 열 = 정면·왼쪽·오른쪽·뒤·앉기·뒷앉기. 6배."""
    z = 6
    rows = [("m", None, "남 기본")] + [("m", k, STYLE_NAME[k]) for k in H.STYLES if kind_of(k) == "m"] \
        + [("f", None, "여 기본")] + [("f", k, STYLE_NAME[k]) for k in H.STYLES if kind_of(k) == "f"]
    cols = [("south", 0), ("west", 0), ("east", 0), ("north", 0), "sit", "sit_n"]
    cw, rh = FW * z + 10, FH * z * 0 + 20 * z + 18
    cv = Image.new("RGBA", (110 + cw * len(cols), rh * len(rows) + 10), BG)
    for r, (kind, key, name) in enumerate(rows):
        fr = load(kind, key)
        label(cv, name, 6, 10 + r * rh + 8)
        for i, c in enumerate(cols):
            im = fr[c].crop((0, 0, FW, 20 if c not in ("sit", "sit_n") else 26)) if c in cols else fr[c]
            paste(cv, im, 110 + i * cw, 10 + r * rh, z)
    return cv


def preview_colors():
    z = 4
    cw = FW * z + 6
    keys = list(H.STYLES)
    cv = Image.new("RGBA", (110 + cw * 8, (FH * z // 2 + 12) * len(keys) + 10), BG)
    for r, key in enumerate(keys):
        label(cv, STYLE_NAME[key], 6, 10 + r * (FH * z // 2 + 12) + 8)
        for v in range(8):
            fr = load(kind_of(key), key, v)
            paste(cv, fr[("south", 0)].crop((0, 0, FW, 20)), 110 + v * cw, 10 + r * (FH * z // 2 + 12), z)
    return cv


HAT_KEYS = ["hat_beanie", "hat_cap", "hat_bucket", "hat_earmuff", "hat_fedora", "hat_trapper", "hat_santa", "hat_reindeer"]


def hat_layer(hat, kind, d, c="0"):
    sheet = Image.open(HATS / f"{hat}_{kind}.png").convert("RGBA")
    col = int(c)
    r = DIRS.index(d)
    return sheet.crop((col * FW, r * FH, (col + 1) * FW, (r + 1) * FH))


def with_hat(person, hat_im, dy):
    cell = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    cell.alpha_composite(person)
    h = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    h.alpha_composite(hat_im, (0, -dy)) if dy else h.alpha_composite(hat_im)
    cell.alpha_composite(h)
    return cell


def clip_above(person, kind, d):
    """제안 C: 기본 머리 꼭대기 행 위로 솟은 머리카락(똥머리 매듭·곱슬 윗부풀)을 지운다(모자를 쓰면 모자 안에 눌린 모습)."""
    bi = load(kind, None)[(d, 0)]
    top = min((y for y in range(FH) for x in range(FW) if bi.getpixel((x, y))[3]), default=FH)
    im = person.copy()
    for y in range(min(top, FH)):
        for x in range(FW):
            im.putpixel((x, y), (0, 0, 0, 0))
    return im


def preview_hats(mode):
    """스타일 행 x (모자 없음 + 모자 8종) 열, 정면·왼쪽 두 줄. mode: asis(제안 A, 모자를 그대로 얹음) · raised(B, 머리가 솟은 만큼 모자를 올림) · clipped(C, 솟은 머리를 모자 쓰면 지움)."""
    raised = mode == "raised"
    z = 4
    keys = list(H.STYLES)
    cw = FW * z + 6
    rh = 20 * z * 2 + 16
    cv = Image.new("RGBA", (110 + cw * (1 + len(HAT_KEYS)), rh * len(keys) + 22), BG)
    for i, h in enumerate(["없음"] + [k[4:] for k in HAT_KEYS]):
        label(cv, h, 110 + i * cw + 4, 4)
    rises = json.loads((OUT / "build_report.json").read_text())
    for r, key in enumerate(keys):
        kind = kind_of(key)
        fr = load(kind, key)
        rs = rises[key]["rise"]
        label(cv, STYLE_NAME[key], 6, 22 + r * rh + 8)
        for j, d in enumerate(("south", "west")):
            dy = max(0, rs[d]) if raised else 0
            for i, hat in enumerate([None] + HAT_KEYS):
                person = clip_above(fr[(d, 0)], kind, d) if (mode == "clipped" and hat is not None) else fr[(d, 0)]
                im = person if hat is None else with_hat(person, hat_layer(hat, kind, d), dy)
                paste(cv, im.crop((0, 0, FW, 20)), 110 + i * cw, 22 + r * rh + j * (20 * z + 6), z)
    return cv


def plaza_scene(z):
    """광장 실제 비율: 포장석 위에 같은 스타일을 한 줄로 세운다(남 기본·3종 / 여 기본·4종, 정면 + 오른쪽 걷기 + 앉기). z=2 또는 3."""
    items = [("m", None)] + [("m", k) for k in H.STYLES if kind_of(k) == "m"] + [("f", None)] + [("f", k) for k in H.STYLES if kind_of(k) == "f"]
    cw, ch = FW * z + 8 * z, FH * z + 6 * z
    cols = len(items)
    cv = Image.new("RGBA", (cw * cols + 8 * z, ch * 3 + 8 * z), PLAZA_A)
    px = cv.load()
    for y in range(cv.height):
        for x in range(cv.width):
            if ((x // (16 * z)) + (y // (16 * z))) % 2:
                px[x, y] = PLAZA_B
    for i, (kind, key) in enumerate(items):
        fr = load(kind, key)
        x = 8 * z // 2 + i * cw
        for j, im in enumerate((fr[("south", 0)], fr[("west", 2)], fr["sit"])):
            paste(cv, im, x, 4 * z + j * ch, z)
    return cv


def preview():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for key in H.STYLES:
        preview_style(key).save(PREVIEW / f"style_{key}.png")
    preview_compare().save(PREVIEW / "compare_all.png")
    preview_colors().save(PREVIEW / "colors_8.png")
    for mode, name in (("asis", "hats_A_as_is"), ("raised", "hats_B_raised"), ("clipped", "hats_C_clipped")):
        preview_hats(mode).save(PREVIEW / f"{name}.png")
    plaza_scene(2).save(PREVIEW / "plaza_2x.png")
    plaza_scene(3).save(PREVIEW / "plaza_3x.png")
    print("확인 시트:", PREVIEW)


PUBLISH = CHARS  # 게임 에셋: client/public/assets/characters/<스타일>[_hat]/{m|f}_{v}[_sit|_sit_n].png (T86, ADR-171)


def publish():
    """build 산출물 중 게임이 쓰는 PNG(스타일 폴더 9개)를 characters/ 아래로 복사한다. 색 대응표·리포트는 복사하지 않는다."""
    import shutil
    n = 0
    for folder in sorted(p for p in OUT.iterdir() if p.is_dir()):
        dest = PUBLISH / folder.name
        dest.mkdir(parents=True, exist_ok=True)
        for f in sorted(folder.glob("*.png")):
            shutil.copyfile(f, dest / f.name)
            n += 1
    print(f"게임 에셋 {n}장 → {PUBLISH}")


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["publish"]:
        publish()
    elif sys.argv[1:] == ["preview"]:
        preview()
    else:
        raise SystemExit(__doc__)

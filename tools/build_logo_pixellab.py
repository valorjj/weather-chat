#!/usr/bin/env python3
"""PixelLab로 '말풍선 + 해·구름' 로고 후보 4개를 만들고 비교 시트를 그린다 (ADR-070, 표준 라이브러리만).
API: POST /v2/create-image-pro-flash (32x32, 투명 배경, target_palette) → GET /v2/background-jobs/{id} 폴링 → base64 PNG 저장.
키는 환경변수 PIXEL_LAB_API_KEY 또는 루트 .env에서 읽고 출력하지 않는다.
실행:  python3 tools/build_logo_pixellab.py generate [번호...]   (후보 생성, 번호 생략 시 1~4, 호출마다 5회 차감)
       python3 tools/build_logo_pixellab.py sheet               (저장된 candidate_N.png로 contact_sheet.png 생성)
       python3 tools/build_logo_pixellab.py icons               (선택한 candidate_2.png로 client/public 파비콘·애플 아이콘·og-image 생성, API 호출 없음)
"""
import base64, json, os, struct, sys, time, urllib.request, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "pixellab_logo"
API = "https://api.pixellab.ai/v2"
INK = "#0a0d13"
COMMON = ("pixel art app icon, a rounded square speech bubble with a small tail at the bottom left, "
          "containing a round yellow sun peeking out behind a small sky blue cloud, "
          "very thick dark outline, flat colors, no shading, high contrast, simple bold shapes, "
          "centered, no text, no letters")
CANDS = {
    1: dict(extra="white speech bubble, sun at upper right, cloud at lower left", colors=[INK, "#ffffff", "#ffcf5a", "#6cb6ff"]),
    2: dict(extra="sky blue speech bubble, sun at upper left, white cloud at lower right", colors=[INK, "#6cb6ff", "#ffcf5a", "#ffffff"]),
    3: dict(extra="cream speech bubble, big sun in the center with a small cloud covering its lower half, 2px outline", colors=[INK, "#f4ecd8", "#ffcf5a", "#8ec9ff"]),
    4: dict(extra="dark navy speech bubble with a light outline, bright yellow sun at top, white cloud at bottom", colors=[INK, "#2f3442", "#ffcf5a", "#ffffff", "#6cb6ff"]),
}
SIZE = 32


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
        "Authorization": "Bearer " + key(), "Content-Type": "application/json", "User-Agent": "weather-chat-logo/1"},
        data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {path}: {e.read().decode()[:300]}")


def find_b64(o):
    """응답 어디에 있든 base64 PNG 하나를 찾는다."""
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
    c = CANDS[n]
    body = {"description": COMMON + ", " + c["extra"], "image_size": {"width": SIZE, "height": SIZE}, "no_background": True,
            "target_palette": {"colors": c["colors"], "max_colors": len(c["colors"])}}
    job = call("POST", "/create-image-pro-flash", body)
    jid = job["background_job_id"]
    for _ in range(60):
        time.sleep(4)
        st = call("GET", f"/background-jobs/{jid}")
        if st.get("status") in ("completed", "failed"):
            break
    if st.get("status") != "completed":
        raise SystemExit(f"후보 {n} 실패: {str(st)[:300]}")
    b64 = find_b64(st.get("last_response"))
    if not b64:
        raise SystemExit("PNG 없음: " + json.dumps({k: type(v).__name__ for k, v in (st.get('last_response') or {}).items()}))
    (OUT / f"candidate_{n}.png").write_bytes(base64.b64decode(b64))
    meta = OUT / "params.json"
    m = json.loads(meta.read_text()) if meta.exists() else {}
    m[str(n)] = {"endpoint": "/v2/create-image-pro-flash", "request": body, "usage": st.get("last_response", {}).get("usage"),
                 "estimated_generations": job.get("estimated_generations")}
    meta.write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print(f"후보 {n} 저장 (예상 {job.get('estimated_generations')}회)")


# ------------------------------------------------------------ PNG 입출력·시트
def read_png(path):
    b = path.read_bytes()
    pos, idat = 8, b""
    while pos < len(b):
        n = struct.unpack(">I", b[pos:pos + 4])[0]
        tag, data = b[pos + 4:pos + 8], b[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", data[:10])
            assert depth == 8 and ctype in (2, 6), (depth, ctype)
        elif tag == b"IDAT":
            idat += data
        pos += 12 + n
    bpp = 4 if ctype == 6 else 3
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f = raw[y * (stride + 1)]
        cur = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = cur[i - bpp] if i >= bpp else 0
            up = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1: cur[i] = (cur[i] + a) & 255
            elif f == 2: cur[i] = (cur[i] + up) & 255
            elif f == 3: cur[i] = (cur[i] + (a + up) // 2) & 255
            elif f == 4:
                p = a + up - c
                pa, pb, pc = abs(p - a), abs(p - up), abs(p - c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else (up if pb <= pc else c))) & 255
        rows.append([tuple(cur[x * bpp:x * bpp + bpp]) + ((255,) if bpp == 3 else ()) for x in range(w)])
        prev = cur
    return w, h, rows


def write_png(path, w, h, rows):
    raw = b"".join(b"\0" + bytes(v for px in row for v in px) for row in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def scaled(rows, w, h, size):
    """최근접 이웃으로 size x size (w=h 정사각 가정)."""
    return [[rows[y * h // size][x * w // size] for x in range(size)] for y in range(size)]


def sheet():
    SIZES, PAD = (16, 32, 128), 8
    cell_w = sum(SIZES) + PAD * (len(SIZES) + 1)
    cell_h = 128 + PAD * 2
    cands = [n for n in CANDS if (OUT / f"candidate_{n}.png").exists()]
    W, H = cell_w * 2, cell_h * len(cands)
    img = [[(0, 0, 0, 0)] * W for _ in range(H)]
    for r, n in enumerate(cands):
        w, h, rows = read_png(OUT / f"candidate_{n}.png")
        for side, bg in enumerate(((240, 240, 236, 255), (27, 27, 36, 255))):
            x0, y0 = side * cell_w, r * cell_h
            for y in range(cell_h):
                for x in range(cell_w):
                    img[y0 + y][x0 + x] = bg
            x = x0 + PAD
            for s in SIZES:
                tile = scaled(rows, w, h, s) if s != w else rows
                yy = y0 + (cell_h - s) // 2
                for j in range(s):
                    for i in range(s):
                        p = tile[j][i]
                        if p[3]:
                            a = p[3] / 255
                            b = img[yy + j][x + i]
                            img[yy + j][x + i] = tuple(int(p[k] * a + b[k] * (1 - a)) for k in range(3)) + (255,)
                x += s + PAD
    write_png(OUT / "contact_sheet.png", W, H, img)
    print("contact_sheet.png", W, H, "후보", cands)


# ------------------------------------------------------------ 아이콘 변환 (ADR-070, API 호출 없음)
CHOSEN = OUT / "candidate_2.png"
PUBLIC = ROOT / "client" / "public"
SITE_BG = (38, 50, 77, 255)  # #26324d: 사이트 남색 계열이되 로고의 #0a0d13 외곽선이 배경에 묻히지 않도록 한 단계 밝게
STRIPE_BG = (44, 58, 88, 255)


def shrink_half(rows, w, h):
    """2x2 블록마다 불투명 칸이 2개 이상이면 가장 많은 색(동률은 어두운 쪽=외곽선 우선)으로, 아니면 투명. 모양 뭉개짐 방지용 16px 규칙."""
    out = []
    for y in range(0, h, 2):
        row = []
        for x in range(0, w, 2):
            block = [rows[y + j][x + i] for j in (0, 1) for i in (0, 1) if rows[y + j][x + i][3] > 0]
            if len(block) < 2:
                row.append((0, 0, 0, 0))
                continue
            best = max(set(block), key=lambda c: (block.count(c), -sum(c[:3])))
            row.append(best)
        out.append(row)
    return out


def enlarge(rows, k):
    """정수 배 최근접 확대."""
    return [[px for px in row for _ in range(k)] for row in rows for _ in range(k)]


def paste(canvas, tile, x0, y0):
    for j, row in enumerate(tile):
        for i, p in enumerate(row):
            if p[3]:
                canvas[y0 + j][x0 + i] = p[:3] + (255,)


def solid(w, h, color):
    return [[color] * w for _ in range(h)]


def write_ico(path, png_files):
    """PNG 내장 ICO (크기별 PNG 바이트를 그대로 담는다)."""
    blobs = [(int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"), b) for b in (f.read_bytes() for f in png_files)]
    head = struct.pack("<HHH", 0, 1, len(blobs))
    off = 6 + 16 * len(blobs)
    entries = b""
    for w, h, b in blobs:
        entries += struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(b), off)
        off += len(b)
    path.write_bytes(head + entries + b"".join(b for _, _, b in blobs))


def icons():
    w, h, rows = read_png(CHOSEN)
    assert (w, h) == (32, 32)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    write_png(PUBLIC / "favicon-32.png", 32, 32, rows)
    write_png(PUBLIC / "favicon-16.png", 16, 16, shrink_half(rows, w, h))
    write_ico(PUBLIC / "favicon.ico", [PUBLIC / "favicon-16.png", PUBLIC / "favicon-32.png"])
    # apple-touch-icon 180: 로고 128px(4배) + 사방 26px 여백, 불투명 남색 배경
    c = solid(180, 180, SITE_BG)
    paste(c, enlarge(rows, 4), 26, 26)
    write_png(PUBLIC / "apple-touch-icon.png", 180, 180, c)
    # og-image 1200x630: 로고 16배(512px)를 가운데에, 배경은 사이트 남색 + 단순 픽셀 줄무늬(하늘 느낌)
    W, H = 1200, 630
    c = solid(W, H, SITE_BG)
    for y in range(H):
        band = (y // 42) % 2
        if band:
            for x in range(W):
                c[y][x] = STRIPE_BG
    paste(c, enlarge(rows, 16), (W - 512) // 2, (H - 512) // 2)
    write_png(PUBLIC / "og-image.png", W, H, c)
    print("icons 생성:", sorted(p.name for p in PUBLIC.glob("*") if p.is_file()))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["sheet"]:
        sheet()
    elif sys.argv[1:2] == ["icons"]:
        icons()
    elif sys.argv[1:2] == ["generate"]:
        for n in [int(a) for a in sys.argv[2:]] or list(CANDS):
            generate(n)
        sheet()
    else:
        raise SystemExit(__doc__)

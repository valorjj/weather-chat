#!/usr/bin/env python3
"""R17: 승강장 역명판(ADR-120) 후보 PNG를 브라우저 캔버스(Galmuri11)로 그려 저장한다 — 표준 라이브러리만.
갈무리 웹폰트는 Python에서 못 그려서(PIL 없음), 임시 로컬 서버가 `_sign_render.html`(placeSignDraw.ts 규칙을 흉내 낸 캔버스 그림)을 서빙하고
페이지가 만든 PNG를 /save 로 받아 `tools/third_party/subway_platform_candidates/` 에 쓴다. 페이지가 /done 을 보내면 서버가 끝난다.
사용: python3 tools/build_subway_platform_signs.py   → 출력된 주소를 브라우저로 한 번 연다(예: Claude Browser 창). 클라이언트·서버 코드는 읽지도 쓰지도 않는다(역 데이터 json·폰트만 읽음).
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "third_party" / "subway_platform_candidates"
FONT = ROOT / "client" / "public" / "assets" / "fonts" / "Galmuri11.woff2"
STATIONS = ROOT / "server" / "app" / "regions" / "stations.json"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


def write_data():
    d = json.loads(STATIONS.read_text())["stations"]
    rows = []
    for s in d:
        sg = s["sign"]
        rows.append({"name": sg["name"], "roman": sg.get("roman", ""), "lines": [l["id"] for l in sg["lines"]], "main_line": sg["main_line"],
                     "number": sg.get("number", ""), "prev": sg.get("prev", ""), "next": sg.get("next", "")})
    (OUT / "_stations_data.js").write_text("const STATIONS = " + json.dumps(rows, ensure_ascii=False) + ";\n")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/fonts/Galmuri11.woff2":
            data, ct = FONT.read_bytes(), "font/woff2"
        else:
            f = OUT / p.lstrip("/")
            if p in ("/", ""):
                f = OUT / "_sign_render.html"
            if not f.is_file() or OUT not in f.resolve().parents:
                self.send_error(404)
                return
            data = f.read_bytes()
            ct = "text/html; charset=utf-8" if f.suffix == ".html" else "application/javascript; charset=utf-8" if f.suffix == ".js" else "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        u = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if u.path == "/save":
            name = parse_qs(u.query)["name"][0]
            dest = (OUT / name).resolve()
            if OUT not in dest.parents:
                self.send_error(400)
                return
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        elif u.path == "/done":
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    write_data()
    print(f"http://127.0.0.1:{PORT}/", flush=True)
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()

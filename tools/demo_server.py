#!/usr/bin/env python3
"""소품 6종이 모두 켜진 광장을 로컬에서 보기 위한 데모 서버 (실서비스·launchd와 무관, 포트 8081).

사용:
  uv run --directory server python ../tools/demo_server.py   # 데모 서버 (fake Redis·mock LLM·임시 SQLite)
  python3 tools/demo_server.py --seed                        # 실행 중인 데모 서버에 서로 다른 세션으로 제보 주입
클라이언트: WC_DEV_BACKEND=127.0.0.1:8081 npm --prefix client run dev -- --port 5174
mock 제공자에 없는 규칙(얇은 겉옷·마스크)은 이 스크립트 안에서만 덧붙이며 server/ 코드는 바꾸지 않는다.
"""
import json
import os
import sys
import tempfile
import urllib.request
import uuid

PORT = 8081
REPORTS = [  # (닉네임, 제보 문구) — mock 규칙에 걸리도록 고른 문구
    ("우산러", "비가 갑자기 쏟아져요"),
    ("목도리", "칼바람이 너무 매서워요"),
    ("장갑", "손이 얼어서 너무 추워요"),
    ("겉옷", "선선해서 얇은 겉옷 하나 걸쳤어요"),
    ("마스크", "미세먼지가 심해서 마스크 썼어요"),
]


def seed() -> None:
    for nick, text in REPORTS:
        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/api/reports",
            data=json.dumps({"nickname": nick, "location_hint": "강남역", "text": text}).encode(),
            headers={"Content-Type": "application/json", "X-Session-Id": str(uuid.uuid4())},
        )
        with urllib.request.urlopen(req) as r:
            body = json.load(r)
        print(nick, "->", body["result"]["gear_props"], "fallback" if body["is_fallback"] else "")


def serve() -> None:
    tmp = tempfile.mkdtemp(prefix="wc_demo_")
    os.environ.update({
        "WC_USE_FAKE_REDIS": "true", "WC_LLM_PROVIDER": "mock", "WC_PROP_MIN_DISTINCT_REPORTERS": "1",
        "WC_SQLITE_PATH": f"{tmp}/demo.db", "WC_NICKNAME_TAG_SECRET_PATH": f"{tmp}/secret",
        "WC_CLIENT_DIST_PATH": f"{tmp}/none",
    })
    sys.path.insert(0, os.getcwd())  # server/ 에서 실행해야 app 패키지를 찾는다
    from app.harness.providers import mock

    mock._RULES.extend([
        ("MILD_OK", "MATCHES_FORECAST", ["LIGHT_JACKET"], (("겉옷", "겉옷"),), "선선해서 겉옷이 필요해요", "겉옷 챙기세요"),
        ("MILD_OK", "MATCHES_FORECAST", ["MASK_OR_TISSUE"], (("마스크", "마스크"),), "공기가 탁해요", "마스크 챙기세요"),
    ])
    import uvicorn
    from app.main import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=PORT)


if __name__ == "__main__":
    seed() if "--seed" in sys.argv else serve()

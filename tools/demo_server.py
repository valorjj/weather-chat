#!/usr/bin/env python3
"""소품 6종이 모두 켜진 광장을 로컬에서 보기 위한 데모 서버 (실서비스·launchd와 무관, 포트 8081).

사용:
  uv run --directory server python ../tools/demo_server.py   # 데모 서버 (fake Redis·mock LLM·임시 SQLite)
  python3 tools/demo_server.py --seed                        # 실행 중인 데모 서버에 서로 다른 세션으로 제보 주입
  python3 tools/demo_server.py --seed gap-cold|gap-warm|gap-wet  # 체감 차이 카드·연출 확인(ADR-131). 클라이언트는 ?gapdemo=cold-4-5 로도 강제(DEV)
  python3 tools/demo_server.py --seed rain|heavy|snow|wind   # 날씨 연출 확인용: 그 날씨 제보 3건 주입 (ADR-052, 60분 안에 쌓이면 다수)
  DEMO_KMA_TEMP=-18 DEMO_KMA_WIND=10 uv run ...              # 기상청 mock 값 고정(모든 격자, 체감 -31°)
  DEMO_KMA_REAL=1 uv run ...                                 # 실제 기상청 API 사용(기본은 mock — 호출 안 함)
클라이언트: WC_DEV_BACKEND=127.0.0.1:8081 npm --prefix client run dev -- --port 5174
mock 제공자에 없는 규칙(얇은 겉옷·마스크)은 이 스크립트 안에서만 덧붙이며 server/ 코드는 바꾸지 않는다.
"""
import json
import os
import sys
import tempfile
import urllib.request
import uuid

PORT = int(os.environ.get("DEMO_PORT", "8081"))  # 다른 데모와 겹치면 DEMO_PORT=8082 처럼 바꾼다
REPORTS = [  # (닉네임, 제보 문구) — mock 규칙에 걸리도록 고른 문구
    ("우산러", "비가 갑자기 쏟아져요"),
    ("목도리", "칼바람이 너무 매서워요"),
    ("장갑", "손이 얼어서 너무 추워요"),
    ("겉옷", "선선해서 얇은 겉옷 하나 걸쳤어요"),
    ("마스크", "미세먼지가 심해서 마스크 썼어요"),
]


SCENARIOS = {  # 날씨 연출(ADR-052) 확인용: 같은 분위기 제보 3건
    "rain": ["비가 갑자기 쏟아져요", "소나기 와요 우산 필요", "비 와서 우산 챙겼어요"],
    "heavy": ["폭우에 바람까지 너무 세요", "폭우라 우산도 소용없어요", "폭우 쏟아져요"],
    "snow": ["눈 와서 길이 미끄러워요", "눈길 미끄러워요 조심", "눈이 펑펑 와요"],
    "wind": ["칼바람이 매서워요", "바람이 너무 세요", "바람 때문에 쌀쌀해요"],
    # 체감 차이(ADR-131): forecast_gap은 서버가 기상청 실황과 견줘 정하므로 '예보보다' 표현으로 방향을 정한다
    "gap-cold": ["예보보다 훨씬 춥네요 칼바람", "예보보다 춥고 바람이 매서워요", "예보보다 너무 추워요 칼바람"],
    "gap-warm": ["예보보다 덥고 습해요 후텁지근", "예보보다 더워요 덥고 습해요", "찜통처럼 덥고 습해요 후텁지근"],
    "gap-wet": ["갑자기 비가 쏟아져요", "소나기 와요 우산 필요", "비 와서 우산 챙겼어요"],
}


def seed(scenario=None) -> None:
    reports = [(f"{scenario}{i}", t) for i, t in enumerate(SCENARIOS[scenario], 1)] if scenario else REPORTS
    for nick, text in reports:
        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/api/reports",
            data=json.dumps({"nickname": nick, "location_hint": "강남역", "text": text}).encode(),
            headers={"Content-Type": "application/json", "X-Session-Id": str(uuid.uuid4())},
        )
        with urllib.request.urlopen(req) as r:
            body = json.load(r)
        print(nick, "->", body["result"]["gear_props"], "fallback" if body["is_fallback"] else "")


def kma_env() -> dict[str, str]:
    """데모의 기상청 환경 변수. 기본은 mock(실제 API 호출 없음, 지역을 옮길 때마다 격자 호출이 생기므로)."""
    if os.environ.get("DEMO_KMA_REAL"):
        return {}
    env = {"WC_KMA_PROVIDER": "mock"}
    if os.environ.get("DEMO_KMA_TEMP"):  # 전광판 긴 숫자 확인용: DEMO_KMA_TEMP=-18 DEMO_KMA_WIND=10
        env["WC_KMA_MOCK_TEMP"] = os.environ["DEMO_KMA_TEMP"]
    if os.environ.get("DEMO_KMA_WIND"):
        env["WC_KMA_MOCK_WIND"] = os.environ["DEMO_KMA_WIND"]
    return env


def serve() -> None:
    tmp = tempfile.mkdtemp(prefix="wc_demo_")
    os.environ.update({
        "WC_USE_FAKE_REDIS": "true", "WC_LLM_PROVIDER": "mock", "WC_PROP_MIN_DISTINCT_REPORTERS": "1",
        "WC_SQLITE_PATH": f"{tmp}/demo.db", "WC_NICKNAME_TAG_SECRET_PATH": f"{tmp}/secret",
        "WC_CLIENT_DIST_PATH": f"{tmp}/none",
    })
    sys.path.insert(0, os.getcwd())  # server/ 에서 실행해야 app 패키지를 찾는다
    os.environ.update(kma_env())
    from app.harness.providers import mock

    mock._RULES.extend([
        ("MILD_OK", "MATCHES_FORECAST", ["LIGHT_JACKET"], (("겉옷", "겉옷"),), "선선해서 겉옷이 필요해요", "겉옷 챙기세요"),
        ("MILD_OK", "MATCHES_FORECAST", ["MASK_OR_TISSUE"], (("마스크", "마스크"),), "공기가 탁해요", "마스크 챙기세요"),
        ("HEAVY_RAIN_WIND", "UNEXPECTED_PRECIPITATION_OR_WIND", ["UMBRELLA"], (("폭우", "폭우"),), "비바람이 거세요", "우산 조심하세요"),
    ])
    mock._RULES.insert(0, mock._RULES.pop())  # 폭우를 '비'보다 먼저 판정
    import uvicorn

    from app.main import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=PORT)


if __name__ == "__main__":
    if "--seed" in sys.argv:
        rest = sys.argv[sys.argv.index("--seed") + 1:]
        seed(rest[0] if rest else None)
    else:
        serve()

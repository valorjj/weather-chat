import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.harness.schema import fallback_output
from app.main import create_app

T0 = 1_800_000_000


class FakeBroadcaster:
    def __init__(self):
        self.messages: list[dict] = []

    async def broadcast(self, message: dict) -> None:
        self.messages.append(message)


class BrokenProvider:
    async def generate(self, text, location_hint):
        raise RuntimeError("boom")


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, USE_FAKE_REDIS=True, SQLITE_PATH=tmp_path / "t.db")


@pytest.fixture
def bc():
    return FakeBroadcaster()


@pytest.fixture
def client(settings, bc):
    app = create_app(settings)
    app.state.broadcaster = bc
    app.state.clock = lambda: T0
    with TestClient(app) as c:
        yield c


def sid() -> dict:
    return {"X-Session-Id": str(uuid.uuid4())}


def body(**kw) -> dict:
    return {"nickname": "민수", "location_hint": "", "text": "비가 갑자기 와요", **kw}


def test_created_format(client):
    r = client.post("/api/reports", json=body(), headers=sid())
    assert r.status_code == 201
    j = r.json()
    assert isinstance(j["report_id"], int)
    assert j["is_fallback"] is False
    assert j["result"]["weather_mood"] == "SUDDEN_RAIN"
    assert j["result"]["gear_props"] == ["UMBRELLA"]


def test_cooldown_429(client):
    h = sid()
    assert client.post("/api/reports", json=body(), headers=h).status_code == 201
    r = client.post("/api/reports", json=body(), headers=h)
    assert r.status_code == 429
    j = r.json()
    assert j["detail"] == "cooldown"
    assert isinstance(j["retry_after_seconds"], int) and j["retry_after_seconds"] > 0


@pytest.mark.parametrize(
    "payload",
    [
        body(text="시발 비와요"),
        body(nickname="시발"),
        body(location_hint="카톡 주세요"),
        body(text=""),
        body(text="가" * 121),
        body(nickname="가" * 11),
        body(nickname="   "),
        body(location_hint="가" * 31),
    ],
)
def test_422_input_and_does_not_consume_cooldown(client, payload):
    h = sid()
    assert client.post("/api/reports", json=payload, headers=h).status_code == 422
    assert client.post("/api/reports", json=body(), headers=h).status_code == 201


def test_422_session_header(client):
    assert client.post("/api/reports", json=body()).status_code == 422
    r = client.post("/api/reports", json=body(), headers={"X-Session-Id": "nope"})
    assert r.status_code == 422


def test_two_sessions_activate_umbrella(client):
    assert client.get("/api/board").json()["active_props"] == []
    client.post("/api/reports", json=body(), headers=sid())
    assert client.get("/api/board").json()["active_props"] == []
    client.post("/api/reports", json=body(nickname="영희"), headers=sid())
    b = client.get("/api/board").json()
    assert b["active_props"] == ["UMBRELLA"]
    assert b["prop_reporter_counts"] == {"UMBRELLA": 2}
    assert b["dominant_mood"] == "SUDDEN_RAIN"
    assert len(b["recent_reports"]) == 2


def test_report_added_broadcast(client, bc):
    r = client.post("/api/reports", json=body(), headers=sid())
    assert len(bc.messages) == 1
    m = bc.messages[0]
    assert m["type"] == "report_added"
    assert m["report"]["report_id"] == r.json()["report_id"]
    assert m["board"]["top_keywords"]


def test_fallback_not_aggregated_nor_broadcast(settings, bc):
    app = create_app(settings)
    app.state.broadcaster = bc
    app.state.clock = lambda: T0
    with TestClient(app) as c:
        app.state.provider = BrokenProvider()
        r = c.post("/api/reports", json=body(text="점심 뭐 먹지"), headers=sid())
        assert r.status_code == 201
        assert r.json()["is_fallback"] is True
        assert r.json()["result"] == fallback_output().model_dump()
        b = c.get("/api/board").json()
        assert b["top_keywords"] == [] and b["recent_reports"] == []
        assert b["dominant_mood"] == "UNCLEAR"
        assert bc.messages == []
        h = sid()
        c.post("/api/reports", json=body(), headers=h)
        assert c.post("/api/reports", json=body(), headers=h).status_code == 429


def test_vllm_down_rules_backup_is_aggregated(settings, bc):
    """ADR-096: 제공자 실패 + 규칙이 잡으면 정상 집계, 경로는 result_json 메타에."""
    app = create_app(settings)
    app.state.broadcaster = bc
    app.state.clock = lambda: T0
    with TestClient(app) as c:
        app.state.provider = BrokenProvider()
        r = c.post(
            "/api/reports",
            json=body(text="지금 비오거든? 비와서 우산 챙겨야함"),
            headers=sid(),
        )
        assert r.status_code == 201 and r.json()["is_fallback"] is False
        assert r.json()["result"]["weather_mood"] == "SUDDEN_RAIN"
        assert "_meta" not in r.json()["result"]
        b = c.get("/api/board").json()
        assert b["dominant_mood"] == "SUDDEN_RAIN" and b["recent_reports"]
        assert any(m.get("type") == "report_added" for m in bc.messages)
        row = app.state.repo._conn.execute("SELECT result_json FROM reports").fetchone()
        assert json.loads(row["result_json"])["_meta"]["source"] == "rules"


def test_board_empty(client):
    b = client.get("/api/board").json()
    assert b["region_code"] == "SEOUL_GANGNAM"
    assert b["generated_at"].endswith("Z")

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import SERVER_DIR, Settings
from app.room.broadcaster import NullBroadcaster


def test_health_mock(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "llm_provider": "mock", "llm": "mock"}


def test_health_vllm_reports_setting():
    from fastapi.testclient import TestClient

    from app.main import create_app

    s = Settings(_env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="m")
    with TestClient(create_app(s)) as c:
        assert c.get("/api/health").json()["llm_provider"] == "vllm"


def _vllm_client(monkeypatch, results):
    """probe_vllm 을 results(순서대로 소비되는 bool 리스트)로 대체한 vllm 설정 앱."""
    from fastapi.testclient import TestClient

    from app.api import health
    from app.main import create_app

    calls = []

    async def fake_probe(base_url, timeout=2.0):
        calls.append(base_url)
        return results.pop(0)

    monkeypatch.setattr(health, "probe_vllm", fake_probe)
    s = Settings(
        _env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="m",
        VLLM_BASE_URL="http://100.1.2.3:8000/v1", USE_FAKE_REDIS=True,
    )  # fmt: skip
    return TestClient(create_app(s)), calls


def test_health_vllm_ok_hides_internals(monkeypatch):
    c, _ = _vllm_client(monkeypatch, [True])
    with c:
        r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "llm_provider": "vllm", "llm": "ok"}
    assert "100.1.2.3" not in r.text


def test_health_vllm_down_is_degraded_but_200(monkeypatch):
    c, _ = _vllm_client(monkeypatch, [False])
    with c:
        r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "degraded", "llm_provider": "vllm", "llm": "down"}
    assert "100.1.2.3" not in r.text


def test_health_vllm_cached_30s_then_rechecked(monkeypatch):
    c, calls = _vllm_client(monkeypatch, [True, False])
    now = [1000]
    with c:
        c.app.state.clock = lambda: now[0]
        assert c.get("/api/health").json()["llm"] == "ok"
        now[0] += 29
        assert c.get("/api/health").json()["llm"] == "ok"  # 캐시
        assert len(calls) == 1
        now[0] += 2  # 31초 경과
        assert c.get("/api/health").json()["llm"] == "down"
        assert len(calls) == 2


async def test_probe_vllm_real_http(monkeypatch):
    import httpx

    from app.api import health

    def handler(request):
        assert request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": []})

    real = httpx.AsyncClient
    monkeypatch.setattr(
        health.httpx, "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )  # fmt: skip
    assert await health.probe_vllm("http://x:8000/v1/") is True

    def boom(request):
        raise httpx.ConnectError("no")

    monkeypatch.setattr(
        health.httpx, "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(boom), **kw),
    )  # fmt: skip
    assert await health.probe_vllm("http://x:8000/v1") is False


def test_vllm_requires_model():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="")


def test_defaults():
    s = Settings(_env_file=None)
    assert s.ROOM_CAPACITY == 20 and s.REPORT_COOLDOWN_SECONDS == 300
    assert s.LLM_PROVIDER == "mock" and s.USE_FAKE_REDIS is False


def test_relative_paths_resolve_against_server_dir(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    s = Settings(_env_file=None)
    assert s.SQLITE_PATH == SERVER_DIR / "data/weather_chat.db"
    assert s.MAP_PATH.is_absolute()
    assert s.MAP_PATH == (SERVER_DIR / "../client/public/assets/maps/gangnam_plaza.json").resolve()


def test_absolute_path_kept(tmp_path):
    s = Settings(_env_file=None, SQLITE_PATH=tmp_path / "x.db")
    assert s.SQLITE_PATH == Path(tmp_path / "x.db")


def test_env_prefix(monkeypatch):
    monkeypatch.setenv("WC_ROOM_CAPACITY", "2")
    assert Settings(_env_file=None).ROOM_CAPACITY == 2


async def test_null_broadcaster():
    assert await NullBroadcaster().broadcast({"type": "x"}) is None


def test_app_state_broadcaster(client):
    # T5: lifespan 에서 NullBroadcaster 가 room manager 로 교체된다
    assert client.app.state.broadcaster is client.app.state.room


def test_board_has_player_count_and_capacity(client):
    """입장 전 '현관'용 읽기 전용 필드(ADR-070). 기존 BoardSnapshot 필드는 그대로."""
    b = client.get("/api/board").json()
    assert b["player_count"] == 0
    assert b["capacity"] >= 1
    assert "dominant_mood" in b and "top_keywords" in b


def test_board_player_count_follows_join(client):
    import uuid

    with client.websocket_connect("/ws/room") as ws:
        join = {"type": "join", "session_id": str(uuid.uuid4()), "nickname": "현관"}
        join["character"] = "m"
        ws.send_json(join)
        assert ws.receive_json()["type"] == "welcome"
        assert client.get("/api/board").json()["player_count"] == 1

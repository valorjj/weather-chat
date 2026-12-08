from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import SERVER_DIR, Settings
from app.room.broadcaster import NullBroadcaster


def test_health_mock(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "llm_provider": "mock"}


def test_health_vllm_reports_setting():
    from fastapi.testclient import TestClient

    from app.main import create_app

    s = Settings(_env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="m")
    with TestClient(create_app(s)) as c:
        assert c.get("/api/health").json()["llm_provider"] == "vllm"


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

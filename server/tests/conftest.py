import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, USE_FAKE_REDIS=True)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


@pytest.fixture(autouse=True)
def _tag_secret(monkeypatch):
    """테스트가 server/data 에 비밀값 파일을 만들지 않도록 고정 비밀값을 쓴다."""
    monkeypatch.setenv("WC_NICKNAME_TAG_SECRET", "test-secret")


@pytest.fixture(autouse=True)
def _no_metrics_port(monkeypatch):
    """테스트가 지표 포트를 열어 개발·운영 서버와 부딪치지 않게 끈다."""
    monkeypatch.setenv("WC_METRICS_PORT", "0")
    monkeypatch.setenv("WC_WORKER_METRICS_PORT", "0")

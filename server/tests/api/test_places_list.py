"""GET /api/places — 고르기 화면용 정적 목록."""

from fastapi.testclient import TestClient

from app.main import create_app
from app.regions import all_places, all_regions


def test_places_list(tmp_path):
    from app.config import Settings

    db = str(tmp_path / "t.db")
    settings = Settings(USE_FAKE_REDIS=True, LLM_PROVIDER="mock", SQLITE_PATH=db)
    app = create_app(settings)
    with TestClient(app) as c:
        r = c.get("/api/places")
        assert r.status_code == 200
        assert r.headers["cache-control"] == "public, max-age=300"
        body = r.json()
        assert len(body["regions"]) == len(all_regions())
        assert len(body["places"]) == len(all_places())
        assert {"code", "label", "group", "living_area", "center"} == set(body["regions"][0])
        assert {"id", "kind", "region", "label", "template", "variant"} == set(body["places"][0])
        assert any(p["id"] == "gu-gangnam" for p in body["places"])

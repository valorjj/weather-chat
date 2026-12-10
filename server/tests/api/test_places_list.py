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
        place_keys = {"id", "kind", "region", "label", "template", "variant", "sign", "aliases"}
        assert place_keys == set(body["places"][0])
        assert any(p["id"] == "gu-gangnam" for p in body["places"])
        # 이름판 로마자는 클라이언트까지 와야 한다(ADR-103 회귀: sign 이 빠져 한글만 보였음)
        by_id = {p["id"]: p for p in body["places"]}
        assert by_id["gu-seodaemun"]["sign"]["en"] == "Seodaemun-gu"
        # 역 별칭(DDP·총신대입구)이 검색용으로 내려온다(R18)
        assert by_id["stn-dongdaemun-history-culture-park"]["aliases"] == ["DDP"]
        assert by_id["stn-isu"]["aliases"] == ["총신대입구"]
        assert len([p for p in body["places"] if p["kind"] == "station"]) == 307
        areas = [p for p in body["places"] if p["kind"] != "station"]
        assert all(p["sign"] and p["sign"].get("en") for p in areas)

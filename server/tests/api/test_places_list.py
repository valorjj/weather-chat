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
        by_office = {p["id"]: p for p in body["places"]}
        place_keys = {"id", "kind", "region", "label", "template", "variant", "sign", "aliases"}
        assert place_keys == set(body["places"][0])
        # 오피스 지구만 위경도·그룹을 싣는다(ADR-138)
        assert set(by_office["office-pangyo"]) == place_keys | {"lat", "lon", "office_group"}
        assert any(p["id"] == "gu-gangnam" for p in body["places"])
        assert sum(p["kind"] == "office" for p in body["places"]) == 16
        # 이름판 로마자는 클라이언트까지 와야 한다(ADR-103 회귀: sign 이 빠져 한글만 보였음)
        by_id = {p["id"]: p for p in body["places"]}
        assert by_id["gu-seodaemun"]["sign"]["en"] == "Seodaemun-gu"
        # 역 별칭(DDP·총신대입구)이 검색용으로 내려온다(R18)
        assert by_id["stn-dongdaemun-history-culture-park"]["aliases"] == ["DDP"]
        assert by_id["stn-isu"]["aliases"] == ["총신대입구"]
        assert len([p for p in body["places"] if p["kind"] == "station"]) == 424
        areas = [p for p in body["places"] if p["kind"] != "station"]
        assert all(p["sign"] and p["sign"].get("en") for p in areas)


def test_places_list_is_gzipped(tmp_path):
    """R19: 역 424곳 목록(약 250KB)은 gzip으로 내려가고, 풀면 같은 내용·캐시 헤더 유지."""
    from app.config import Settings

    db = str(tmp_path / "t.db")
    settings = Settings(USE_FAKE_REDIS=True, LLM_PROVIDER="mock", SQLITE_PATH=db)
    with TestClient(create_app(settings)) as c:
        raw = c.get("/api/places", headers={"Accept-Encoding": "identity"})
        gz = c.get("/api/places", headers={"Accept-Encoding": "gzip"})
        assert "content-encoding" not in raw.headers and gz.headers["content-encoding"] == "gzip"
        assert gz.headers["cache-control"] == "public, max-age=300"
        assert gz.json() == raw.json()
        assert int(gz.headers["content-length"]) * 5 < len(raw.content)

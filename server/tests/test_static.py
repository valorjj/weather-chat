import logging

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def dist(tmp_path):
    d = tmp_path / "dist"
    (d / "assets/tiles").mkdir(parents=True)
    (d / "assets/maps").mkdir(parents=True)
    (d / "index.html").write_text("<html>plaza</html>")
    (d / "about.html").write_text("<html>about</html>")
    (d / "board.html").write_text("<html>board</html>")
    (d / "assets/about-Ab12Cd34.js").write_text("console.log(2)")
    (d / "assets/index-CWsZXrai.js").write_text("console.log(1)")
    (d / "assets/index-EMh83pvp.css").write_text("body{}")
    (d / "assets/tiles/plaza_tiles.png").write_bytes(b"\x89PNG")
    (d / "assets/maps/gangnam_plaza.json").write_text("{}")
    return d


@pytest.fixture
def web(dist):
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, CLIENT_DIST_PATH=dist)
    with TestClient(create_app(s)) as c:
        yield c


def test_root_serves_index_no_cache(web):
    r = web.get("/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert r.headers["cache-control"] == "no-cache"
    assert "plaza" in r.text


def test_hashed_bundle_immutable(web):
    for name in ("index-CWsZXrai.js", "index-EMh83pvp.css"):
        r = web.get(f"/assets/{name}")
        assert r.status_code == 200
        assert r.headers["cache-control"] == "public, max-age=31536000, immutable"


def test_public_assets_short_cache(web):
    for path in ("/assets/tiles/plaza_tiles.png", "/assets/maps/gangnam_plaza.json"):
        r = web.get(path)
        assert r.status_code == 200
        assert r.headers["cache-control"] == "public, max-age=300"


def test_api_takes_priority(web):
    r = web.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "llm_provider": "mock", "llm": "mock"}


def test_unknown_api_path_is_404_not_index(web):
    r = web.get("/api/nope")
    assert r.status_code == 404
    assert "plaza" not in r.text


def test_no_directory_listing_or_traversal(web):
    assert web.get("/assets/").status_code == 404
    assert web.get("/assets/tiles/").status_code == 404
    assert web.get("/../../etc/passwd").status_code in (400, 404)
    assert web.get("/%2e%2e/%2e%2e/etc/passwd").status_code in (400, 404)


def test_websocket_still_works(web):
    with web.websocket_connect("/ws/room") as ws:
        assert ws.scope["path"] == "/ws/room"


def test_missing_dist_starts_and_root_is_404(tmp_path, caplog):
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, CLIENT_DIST_PATH=tmp_path / "nope")
    with caplog.at_level(logging.WARNING, logger="app.static"):
        app = create_app(s)
    assert "dist" in caplog.text
    with TestClient(app) as c:
        r = c.get("/")
        assert r.status_code == 404
        assert "npm run build" in r.text
        assert c.get("/api/health").status_code == 200
        assert c.get("/index.html").status_code == 404


def test_dist_default_resolves_against_server_dir():
    from app.config import SERVER_DIR

    assert Settings(_env_file=None).CLIENT_DIST_PATH == (SERVER_DIR / "../client/dist").resolve()


def test_about_page_served_without_extension_no_cache(web):
    # ADR-039: /about 과 /about/ 모두 about.html, 캐시는 index.html 과 같이 no-cache
    for path in ("/about", "/about/", "/about.html"):
        r = web.get(path)
        assert r.status_code == 200, path
        assert r.headers["content-type"].startswith("text/html")
        assert r.headers["cache-control"] == "no-cache"
        assert "about" in r.text


def test_about_bundle_is_immutable(web):
    r = web.get("/assets/about-Ab12Cd34.js")
    assert r.headers["cache-control"] == "public, max-age=31536000, immutable"


def test_about_missing_in_dist_is_404_not_index(dist):
    (dist / "about.html").unlink()
    s = Settings(_env_file=None, USE_FAKE_REDIS=True, CLIENT_DIST_PATH=dist)
    with TestClient(create_app(s)) as c:
        assert c.get("/about").status_code == 404
        assert c.get("/").status_code == 200


def test_board_page_served_without_extension_no_cache(web):
    # ADR-121: /board 는 board.html, /api/board(현황판 API)는 그대로
    for path in ("/board", "/board/", "/board.html"):
        r = web.get(path)
        assert r.status_code == 200, path
        assert r.headers["cache-control"] == "no-cache"
        assert "board" in r.text
    assert web.get("/api/board").headers["content-type"].startswith("application/json")


def test_gzip_for_big_text_but_not_images_or_small_files(dist, web):
    """R19 GZipMiddleware: 큰 JS는 압축, 이미지·작은 파일은 그대로, 캐시 헤더 유지."""
    (dist / "assets/index-BigBundle1.js").write_text("console.log('plaza');" * 400)
    (dist / "assets/tiles/big.png").write_bytes(b"\x89PNG" + b"\x00" * 4000)
    r = web.get("/assets/index-BigBundle1.js")
    assert r.headers["content-encoding"] == "gzip" and "plaza" in r.text
    assert r.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert "content-encoding" not in web.get("/assets/tiles/big.png").headers
    assert "content-encoding" not in web.get("/assets/index-CWsZXrai.js").headers
    plain = web.get("/assets/index-BigBundle1.js", headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers

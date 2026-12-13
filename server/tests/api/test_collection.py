"""제보 보상 소품·수집첩 (ADR-167)."""

import random
import secrets
import sqlite3
import uuid
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.trinkets import (
    BY_KEY,
    CATALOG,
    KST,
    code_from_digest,
    normalize_code,
    pick,
    valid_key,
    weather_tags,
)

# 2026-12-14 12:00 KST (겨울)
T0 = int(datetime(2026, 12, 14, 12, 0, tzinfo=KST).timestamp())


def new_key() -> str:
    return secrets.token_urlsafe(32)


def hdr(key: str | None = None, session: str | None = None) -> dict:
    h = {"X-Session-Id": session or str(uuid.uuid4())}
    if key:
        h["X-Collection-Key"] = key
    return h


def rbody(text="비가 갑자기 와요") -> dict:
    return {"nickname": "민수", "location_hint": "", "text": text}


@pytest.fixture
def now():
    return {"t": T0}


@pytest.fixture
def make(tmp_path, now):
    stack = []

    def factory(**kw):
        s = Settings(_env_file=None, USE_FAKE_REDIS=True, SQLITE_PATH=tmp_path / "t.db", **kw)
        app = create_app(s)
        app.state.clock = lambda: now["t"]
        c = TestClient(app)
        c.__enter__()
        c.app.state.collection.rng = random.Random(7)
        stack.append(c)
        return c

    yield factory
    for c in reversed(stack):
        c.__exit__(None, None, None)


@pytest.fixture
def client(make):
    return make()


def report(client, key=None, text="비가 갑자기 와요"):
    return client.post("/api/reports", json=rbody(text), headers=hdr(key))


# ---- 카탈로그 ----
def test_catalog_72_and_groups():
    assert len(CATALOG) == 72
    groups = [t.group for t in CATALOG]
    assert (groups.count("winter"), groups.count("rain"), groups.count("common")) == (10, 6, 56)
    assert all(t.name and t.desc for t in CATALOG)


def test_get_collection_without_key_gives_catalog(client):
    j = client.get("/api/collection").json()
    assert len(j["catalog"]) == 72 and j["owned"] == {} and j["owned_count"] == 0
    assert j["daily_limit"] == 3 and j["total"] == 72
    assert {"key", "name", "desc", "group"} == set(j["catalog"][0])


def test_get_collection_rejects_bad_key_format(client):
    assert client.get("/api/collection", headers={"X-Collection-Key": "short"}).status_code == 422


# ---- 지급 ----
def test_report_grants_one_and_collection_shows_it(client):
    key = new_key()
    r = report(client, key)
    assert r.status_code == 201
    rw = r.json()["reward"]
    assert rw["status"] == "granted" and rw["is_new"] is True
    assert rw["trinket"]["key"] in BY_KEY and rw["granted_today"] == 1
    j = client.get("/api/collection", headers={"X-Collection-Key": key}).json()
    assert list(j["owned"]) == [rw["trinket"]["key"]] and j["owned_count"] == 1
    assert j["granted_today"] == 1


def test_no_key_no_reward(client):
    assert report(client).json()["reward"] is None


def test_bad_key_still_accepts_report_without_reward(client):
    r = client.post(
        "/api/reports",
        json=rbody(),
        headers={"X-Session-Id": str(uuid.uuid4()), "X-Collection-Key": "bad key!"},
    )
    assert r.status_code == 201 and r.json()["reward"] is None


def test_banned_word_report_gives_nothing(client):
    key = new_key()
    r = report(client, key, text="씨발 날씨")
    assert r.status_code == 422
    assert client.get("/api/collection", headers={"X-Collection-Key": key}).json()["owned"] == {}


def test_daily_limit_3_then_done_message_and_kst_boundary(make, now):
    c = make()
    key = new_key()
    for i in range(3):
        rw = report(c, key).json()["reward"]
        assert rw["status"] == "granted" and rw["granted_today"] == i + 1
    done = report(c, key).json()["reward"]
    assert done["status"] == "daily_done" and "trinket" not in done
    assert done["message"] == "오늘 선물은 다 받았어요, 내일 또 만나요"
    # 자정(KST) 직전까지는 그대로, 넘으면 새 하루
    now["t"] = int(datetime(2026, 12, 14, 23, 59, 59, tzinfo=KST).timestamp())
    assert report(c, key).json()["reward"]["status"] == "daily_done"
    now["t"] += 1
    assert report(c, key).json()["reward"]["status"] == "granted"


def test_ip_limit_blocks_new_keys(make):
    c = make(TRINKET_DAILY_LIMIT=3, TRINKET_DAILY_LIMIT_PER_IP=4)
    got = [report(c, new_key()).json()["reward"]["status"] for _ in range(6)]
    assert got == ["granted"] * 4 + ["daily_done"] * 2
    # 새 열쇠로는 수집첩 자체가 생기지 않는다
    k = new_key()
    assert report(c, k).json()["reward"]["status"] == "daily_done"
    assert c.get("/api/collection", headers={"X-Collection-Key": k}).json()["owned"] == {}


def test_fallback_report_gives_nothing(make):
    c = make()

    class Boom:
        async def generate(self, text, hint):
            raise RuntimeError("x")

    c.app.state.provider = Boom()
    r = report(c, new_key(), text="zzz qqq")
    assert r.status_code == 201 and r.json()["is_fallback"] and r.json()["reward"] is None


def test_key_stored_only_as_hash(client, tmp_path):
    key = new_key()
    report(client, key)
    db = sqlite3.connect(tmp_path / "t.db")
    rows = db.execute("SELECT key_hash FROM trinket_keys").fetchall()
    assert len(rows) == 1 and rows[0][0] != key and key not in rows[0][0]
    dump = "".join(db.iterdump())
    assert key not in dump


def test_two_keys_have_separate_collections(client):
    a, b = new_key(), new_key()
    report(client, a)
    assert client.get("/api/collection", headers={"X-Collection-Key": b}).json()["owned"] == {}


# ---- 가중치 ----
def sample(owned, ctx, n=4000):
    rng = random.Random(1)
    counts: dict[str, int] = {}
    for _ in range(n):
        k = pick(rng, owned, ctx)
        counts[k] = counts.get(k, 0) + 1
    return counts


def test_weights_owned_lower_and_weather_higher():
    rain = frozenset({"rain"})
    base = sample(set(), frozenset())
    wet = sample(set(), rain)
    assert wet["raincoat"] > base["raincoat"] * 2
    own = sample({"coffee"}, frozenset())
    assert own["coffee"] < base["coffee"] * 0.6


def test_winter_items_rare_in_summer_common_in_winter():
    summer = sample(set(), frozenset({"clear"}))
    winter = sample(set(), frozenset({"winter", "cold"}))
    assert summer.get("bungeoppang", 0) < winter["bungeoppang"] / 10


def test_weather_tags_from_kma_mood_and_season():
    class K:
        precip, temp_c, sky = "SNOW", -3.0, None

    tags = weather_tags(T0, K(), None)
    assert {"winter", "snow", "cold"} <= tags
    july = int(datetime(2026, 7, 1, 12, tzinfo=KST).timestamp())
    assert "winter" not in weather_tags(july, None, "HOT") and "hot" in weather_tags(
        july, None, "HOT"
    )
    assert "rain" in weather_tags(july, None, "SUDDEN_RAIN")


# ---- 옮기기 코드 ----
def test_transfer_code_format_and_normalize():
    code = code_from_digest(secrets.token_bytes(32))
    assert normalize_code(code) == code
    assert normalize_code(code.lower().replace("-", " ")) == code
    assert normalize_code("nope") is None and normalize_code(12) is None
    assert normalize_code(code + "-X") is None


def test_key_format():
    assert valid_key(new_key()) and not valid_key("a" * 42) and not valid_key("a b" * 20)


def got_collection(c, key):
    return c.get("/api/collection", headers={"X-Collection-Key": key}).json()


def my_code(c, key):
    return c.get("/api/collection/code", headers=hdr(key))


def new_code(c, key):
    return c.post("/api/collection/code/new", headers=hdr(key))


def redeem(c, code, key=None):
    return c.post("/api/collection/redeem", json={"code": code, "key": key or new_key()})


def test_my_code_is_stable_and_redeem_shares_collection(client):
    old = new_key()
    first = report(client, old).json()["reward"]["trinket"]["key"]
    code = my_code(client, old).json()["code"]
    assert my_code(client, old).json()["code"] == code  # 항상 같은 코드
    new = new_key()
    assert redeem(client, code.lower(), new).status_code == 200
    assert list(got_collection(client, new)["owned"]) == [first]
    # 두 열쇠가 같은 수집첩: 하루 상한도 공유, 코드도 같은 코드
    assert got_collection(client, old)["granted_today"] == 1
    assert my_code(client, new).json()["code"] == code
    assert redeem(client, code).status_code == 200  # 코드는 새로 받기 전까지 다시 써도 된다


def test_my_code_needs_existing_collection(client):
    assert client.get("/api/collection/code").status_code == 422
    assert my_code(client, new_key()).status_code == 404
    assert new_code(client, new_key()).status_code == 404


def test_new_code_invalidates_previous_immediately(client):
    key = new_key()
    report(client, key)
    c1 = my_code(client, key).json()["code"]
    c2 = new_code(client, key).json()["code"]
    assert c2 != c1 and my_code(client, key).json()["code"] == c2
    assert redeem(client, c1).status_code == 404  # 옛 코드는 바로 못 쓴다
    assert redeem(client, c2).status_code == 200


def test_codes_differ_between_collections(client):
    a, b = new_key(), new_key()
    report(client, a)
    report(client, b)
    assert my_code(client, a).json()["code"] != my_code(client, b).json()["code"]


def test_new_code_rate_limited(make):
    c = make(TRINKET_TRANSFER_MAKES_PER_IP_HOUR=2)
    key = new_key()
    report(c, key)
    assert new_code(c, key).status_code == 200
    assert new_code(c, key).status_code == 200
    r = new_code(c, key)
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_redeem_wrong_attempts_limited_then_locked_even_for_right_code(make):
    c = make(TRINKET_REDEEM_FAILS_PER_IP=3)
    key = new_key()
    report(c, key)
    code = my_code(c, key).json()["code"]
    bad = code_from_digest(secrets.token_bytes(32))
    for _ in range(3):
        assert redeem(c, bad).status_code == 404
    r = redeem(c, code)
    assert r.status_code == 429 and r.json()["retry_after_seconds"] > 0
    assert "Retry-After" in r.headers


def test_redeem_malformed_counts_as_attempt(make):
    c = make(TRINKET_REDEEM_FAILS_PER_IP=2)
    for _ in range(2):
        assert redeem(c, "zzz").status_code == 404
    assert redeem(c, "zzz").status_code == 429


def test_redeem_global_fail_cap(make):
    c = make(TRINKET_REDEEM_FAILS_PER_IP=100, TRINKET_REDEEM_FAILS_GLOBAL=3)
    for _ in range(3):
        redeem(c, "zzz")
    assert redeem(c, "zzz").status_code == 429


def test_redeem_with_key_in_use_by_other_collection(client):
    a, b = new_key(), new_key()
    report(client, a)
    report(client, b)
    assert redeem(client, my_code(client, a).json()["code"], b).status_code == 409


def test_redeem_bad_key_format(client):
    assert redeem(client, "x", "short").status_code == 422


def test_code_not_stored_in_db(client, tmp_path):
    key = new_key()
    report(client, key)
    code = my_code(client, key).json()["code"]
    new_code(client, key)
    dump = "".join(sqlite3.connect(tmp_path / "t.db").iterdump())
    assert code not in dump and my_code(client, key).json()["code"] not in dump


# ---- 마이그레이션 ----
def test_migration_adds_tables_to_old_db_and_is_repeatable(tmp_path):
    from app.store import CollectionRepo, SqliteReportRepo

    p = tmp_path / "old.db"
    SqliteReportRepo(p).close()  # 수집첩 이전 DB
    names = lambda: {  # noqa: E731
        r[0]
        for r in sqlite3.connect(p).execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert "trinket_items" not in names()
    CollectionRepo(p).close()
    CollectionRepo(p).close()  # 두 번째도 안전
    assert {"trinket_collections", "trinket_keys", "trinket_items", "trinket_grants"} <= names()
    assert "reports" in names()

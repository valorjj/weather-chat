"""쪽지 (ADR-165 A, ADR-168): 위치 검증·필터·상한·밀어내기·만료·공감·소식·신고·초대 방·동시성."""

import json
import secrets
import sqlite3
import threading
from datetime import datetime

import pytest

from app.notes import clean_text
from app.store.notes_repo import NotesRepo
from app.trinkets import KST
from tests.room.conftest import make_map, new_sid

# 2026-12-14 12:00 KST
T0 = int(datetime(2026, 12, 14, 12, 0, tzinfo=KST).timestamp())
NO_LIMIT = dict(NOTE_DAILY_LIMIT=99, NOTE_DAILY_LIMIT_PER_IP=99)


def new_key() -> str:
    return secrets.token_urlsafe(32)


@pytest.fixture
def now():
    return {"t": T0}


@pytest.fixture
def mk(make_client, now):
    """쪽지 테스트용 클라이언트: 정원 6, 주기 작업 끔, 시계 고정."""

    def factory(**kw):
        kw.setdefault("ROOM_CAPACITY", 6)
        kw.setdefault("NOTE_SWEEP_SECONDS", 0)
        kw.setdefault("INVITE_SWEEP_SECONDS", 0)
        c = make_client(**kw)
        c.app.state.clock = lambda: now["t"]
        return c

    yield factory
    for p in list(Peer.open):  # 실패한 테스트가 열어 둔 연결도 닫아야 서버 정리가 멈추지 않는다
        p.close()


class Peer:
    """한 사람(연결). ws 메시지를 읽고 보내는 도우미."""

    open: list = []

    def __init__(self, client, key=None, nick="민수", ip=None, sid=None, place_id=None, **extra):
        self.client, self.key, self.sid = client, key, sid or new_sid()
        headers = {"cf-connecting-ip": ip} if ip else {}
        self.cm = client.websocket_connect("/ws/room", headers=headers)
        self.ws = self.cm.__enter__()
        msg = {"type": "join", "session_id": self.sid, "nickname": nick, **extra}
        if key:
            msg["collection_key"] = key
        if place_id:
            msg["place_id"] = place_id
        self.ws.send_json(msg)
        self.welcome = self.ws.receive_json()
        Peer.open.append(self)

    def close(self):
        if self in Peer.open:
            Peer.open.remove(self)
            self.cm.__exit__(None, None, None)

    def send(self, **m):
        if self.key and "collection_key" not in m and m["type"].startswith("note_"):
            m["collection_key"] = self.key
        self.ws.send_json(m)

    def flush(self):
        """지금까지 도착한 메시지를 모두 모아 돌려준다(잘못된 메시지를 끝 표식으로 보냄)."""
        self.ws.send_json({"type": "zz_marker"})
        out = []
        while True:
            m = self.ws.receive_json()
            if m.get("type") == "error" and m.get("code") == "invalid_message":
                return out
            out.append(m)

    def of(self, typ):
        return [m for m in self.flush() if m["type"] == typ]

    def at(self, x, y):
        """서버가 아는 내 위치를 직접 옮긴다(걷기 규칙이 아닌 쪽지 규칙을 시험하려고)."""
        room = self.client.app.state.hub.rooms[self.welcome["place"]["id"]]
        m = room._members[self.sid]
        m.x, m.y = x, y
        return self

    def add(self, text="좋은 하루", **m):
        self.send(type="note_add", text=text, **m)
        return self

    def reasons(self):
        return [m["reason"] for m in self.of("note_rejected")]


# ---- 본문 ----
def test_clean_text_rules():
    assert clean_text("  오늘  바람   차요 ") == ("오늘 바람 차요", None)
    assert clean_text("가" * 40) == ("가" * 40, None)
    assert clean_text("가" * 41) == (None, "invalid")
    assert clean_text("   ") == (None, "invalid")
    assert clean_text("") == (None, "invalid")
    assert clean_text(None) == (None, "invalid")
    assert clean_text(123) == (None, "invalid")
    assert clean_text("가" * 100000) == (None, "invalid")
    assert clean_text("씨발 날씨") == (None, "banned")
    assert clean_text("전화 010-1234-5678") == (None, "banned")
    assert clean_text("카톡 주세요") == (None, "banned")
    txt, why = clean_text("테헤란로 123 앞")
    assert why is None and "123" not in txt and "***" in txt  # 주소 마스킹


# ---- 놓기·방송·입장 시 목록 ----
def test_add_broadcast_and_welcome_list(mk, clock):
    c = mk()
    a, b = Peer(c, new_key()), Peer(c, new_key())
    a.at(2, 2)
    a.add("오늘 바람 차요")
    ma = a.of("note_added")
    mb = b.of("note_added")
    assert len(ma) == len(mb) == 1
    assert ma[0]["note"]["text"] == "오늘 바람 차요"
    assert (ma[0]["note"]["x"], ma[0]["note"]["y"]) == (2, 2)
    assert ma[0]["note"]["mine"] is True and mb[0]["note"]["mine"] is False
    assert mb[0]["note"]["likes"] == 0 and "author" not in mb[0]["note"]
    # 나중에 들어온 사람은 welcome 에 목록이 실린다(내 것이면 mine)
    c2 = Peer(c, new_key())
    assert [n["text"] for n in c2.welcome["notes"]] == ["오늘 바람 차요"]
    assert c2.welcome["notes"][0]["mine"] is False
    a_again = Peer(c, a.key, sid=a.sid)  # 같은 열쇠(재접속)
    assert a_again.welcome["notes"][0]["mine"] is True
    for p in (a, b, c2, a_again):
        p.close()


def test_welcome_without_notes_has_no_key(mk):
    c = mk()
    p = Peer(c, new_key())
    assert "notes" not in p.welcome  # 기존 클라이언트·테스트가 보던 모양 그대로
    p.close()


def test_note_rooms_are_per_place(mk):
    c = mk()
    a = Peer(c, new_key())
    a.at(2, 2).add()
    assert a.of("note_added")
    other = Peer(c, new_key(), place_id="stn-yeoksam")
    assert "notes" not in other.welcome
    a.close()
    other.close()


# ---- 자리 검증 ----
def test_reject_blocked_oob_taken_sitting(mk, clock, tmp_path):
    col = [0] * 25
    col[1 * 5 + 2] = col[1 * 5 + 3] = 1  # 벤치 밑동 (2,1)(3,1)
    objs = [
        {"id": 10, "name": "spawn_0", "type": "spawn", "x": 32, "y": 32},
        {"id": 3, "name": "board", "type": "board", "x": 0, "y": 64},
        {"id": 9, "name": "bench", "type": "decor_image", "x": 32, "y": 16, "width": 32,
         "height": 16},
    ]  # fmt: skip
    p = tmp_path / "bench_map.json"
    p.write_text(json.dumps(make_map(collision=col, objects=objs)))
    c = mk(MAP_PATH=p, **NO_LIMIT)
    a, b = Peer(c, new_key()), Peer(c, new_key())

    # 앉는 자리(벤치 바로 아래 칸), 앉은 상태, 벽(벤치 밑동), 맵 밖
    a.at(2, 2).add()
    assert a.reasons() == ["bad_tile"]
    a.at(3, 2)
    clock.advance(1500)
    a.add()
    assert a.reasons() == ["bad_tile"]
    clock.advance(1500)
    a.at(2, 1).add()
    assert a.reasons() == ["bad_tile"]
    clock.advance(1500)
    a.at(-1, 0).add()
    assert a.reasons() == ["bad_tile"]
    clock.advance(1500)
    a.at(5, 5).add()
    assert a.reasons() == ["bad_tile"]
    clock.advance(1500)
    # 일반 칸은 통과, 같은 칸 두 번째는 거절
    a.at(0, 0).add("첫 쪽지")
    assert len(a.of("note_added")) == 1
    clock.advance(1500)
    b.at(0, 0).add("겹침")
    assert b.reasons() == ["tile_taken"]
    assert not a.of("note_added")
    a.close()
    b.close()


def test_client_coordinates_are_ignored(mk):
    c = mk()
    a = Peer(c, new_key())
    a.at(2, 2).add(x=0, y=0, place_id="stn-yeoksam")  # 보낸 좌표·장소는 무시
    n = a.of("note_added")[0]["note"]
    assert (n["x"], n["y"]) == (2, 2)
    a.close()


def test_spectator_and_no_key_and_bad_key_rejected(mk, clock):
    c = mk(ROOM_CAPACITY=2, SPECTATOR_CAPACITY=3)
    a, nokey = Peer(c, new_key()), Peer(c)
    spec = Peer(c, new_key())  # 정원 2: 관람자
    assert spec.welcome["you"]["role"] == "spectator"
    spec.add()
    assert spec.reasons() == ["spectator"]
    nokey.add()
    assert nokey.reasons() == ["key_required"]
    clock.advance(1500)
    nokey.add(collection_key="short")
    assert nokey.reasons() == ["key_required"]
    a.close(), spec.close(), nokey.close()


def test_bad_text_rejected_and_masked(mk, clock):
    c = mk(**NO_LIMIT)
    a = Peer(c, new_key())
    a.at(0, 0)
    for text, reason in [
        ("가" * 41, "invalid"),
        ("   ", "invalid"),
        (None, "invalid"),
        (["x"], "invalid"),
        ("씨발 추워", "banned"),
        ("연락 010 1234 5678", "banned"),
    ]:
        clock.advance(1500)
        a.send(type="note_add", text=text)
        assert a.reasons() == [reason], text
    clock.advance(1500)
    a.add("테헤란로 123 앞이 추워")
    n = a.of("note_added")[0]["note"]
    assert "123" not in n["text"] and "***" in n["text"]
    a.close()


def test_rate_limited_between_requests(mk, clock):
    c = mk(**NO_LIMIT)
    a = Peer(c, new_key())
    a.at(0, 0).add()
    a.at(0, 1).add()  # 같은 순간 두 번째
    assert a.reasons() == ["rate_limited"]
    a.close()


# ---- 하루 3장 (KST 경계) · IP 상한 ----
def test_daily_limit_by_key_across_sessions_and_kst_boundary(mk, now, clock):
    now["t"] = int(datetime(2026, 12, 14, 23, 59, 0, tzinfo=KST).timestamp())
    c = mk(NOTE_DAILY_LIMIT_PER_IP=99)
    key = new_key()
    a, a2 = Peer(c, key), Peer(c, key)  # 같은 열쇠의 두 연결
    for i, p in enumerate((a, a2, a, a2)):
        clock.advance(1500)
        p.at(0, i).add(f"쪽지 {i}")
        p.flush()  # 서버가 처리한 뒤 시계를 움직인다(가상 시계)
    assert len(Peer(c, new_key()).welcome["notes"]) == 3  # 넷째는 거절됐다
    # 다른 열쇠는 따로 센다
    other = Peer(c, new_key())
    other.at(4, 4).add()
    assert [m["note"]["mine"] for m in other.of("note_added")] == [True]
    # 자정(KST) 지나면 다시 3장
    now["t"] = int(datetime(2026, 12, 15, 0, 1, 0, tzinfo=KST).timestamp())
    clock.advance(1500)
    a.at(3, 3).add("새 날")
    assert "새 날" in [m["note"]["text"] for m in a.of("note_added")]
    for p in (a, a2, other):
        p.close()


def test_daily_limit_by_ip_across_keys(mk, clock):
    c = mk(NOTE_DAILY_LIMIT_PER_IP=2)
    ps = [Peer(c, new_key(), ip="10.0.0.1") for _ in range(3)]
    for i, p in enumerate(ps):
        clock.advance(1500)
        p.at(0, i).add()
    assert len(ps[0].of("note_added")) == 2
    assert ps[2].reasons() == ["daily_limit"]
    diff_ip = Peer(c, new_key(), ip="10.0.0.2")
    diff_ip.at(4, 0).add()
    assert len(diff_ip.of("note_added")) == 1
    for p in (*ps, diff_ip):
        p.close()


# ---- 장소당 12장(설정 3으로 축소) ----
def test_place_cap_pushes_oldest(mk, clock):
    c = mk(NOTE_PLACE_MAX=3, **NO_LIMIT)
    a, b = Peer(c, new_key()), Peer(c, new_key())
    ids = []
    for i in range(4):
        clock.advance(1500)
        a.at(0, i).add(f"쪽지 {i}")
        ids.append(a.of("note_added")[0]["note"]["id"])
    removed = b.of("note_removed")
    assert [(m["id"], m["reason"]) for m in removed] == [(ids[0], "pushed")]
    late = Peer(c, new_key())
    assert [n["id"] for n in late.welcome["notes"]] == ids[1:]
    for p in (a, b, late):
        p.close()


def test_default_cap_is_twelve(mk, clock):
    c = mk(**NO_LIMIT)
    a = Peer(c, new_key())
    tiles = [(x, y) for y in range(5) for x in range(5) if (x, y) != (1, 1)]  # (1,1) 은 벽
    for i, (x, y) in enumerate(tiles[:13]):
        clock.advance(1500)
        a.at(x, y).add(f"{i}")
        a.flush()
    late = Peer(c, new_key())
    assert len(late.welcome["notes"]) == 12
    assert [n["text"] for n in late.welcome["notes"]][0] == "1"
    a.close()
    late.close()


# ---- 24시간 만료 ----
def test_expiry_filters_and_sweep_broadcasts(mk, now, clock):
    c = mk()
    a, b = Peer(c, new_key()), Peer(c, new_key())
    a.at(0, 0).add()
    nid = a.of("note_added")[0]["note"]["id"]
    b.flush()
    now["t"] = T0 + 86400 - 1
    assert Peer(c, new_key()).welcome["notes"][0]["id"] == nid  # 아직 살아 있음
    now["t"] = T0 + 86400
    assert "notes" not in Peer(c, new_key()).welcome  # 조회 때 거른다(정리 전에도)
    gone = c.portal.call(c.app.state.hub.sweep_notes)
    assert gone == 1
    assert [(m["id"], m["reason"]) for m in b.of("note_removed")] == [(nid, "expired")]
    con = sqlite3.connect(c.app.state.settings.SQLITE_PATH)
    assert con.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 0
    # 만료된 자리는 다시 쓸 수 있고, 하루 상한은 그대로 센다
    clock.advance(1500)
    a.add("다시")
    assert a.of("note_added")
    a.close(), b.close()


# ---- 공감 ----
def test_like_toggle_and_own_and_missing(mk, clock):
    c = mk()
    a, b = Peer(c, new_key()), Peer(c, new_key())
    a.at(0, 0).add()
    nid = a.of("note_added")[0]["note"]["id"]
    b.flush()
    b.send(type="note_like", id=nid)
    ub, ua = b.of("note_updated"), a.of("note_updated")
    assert ub == [{"type": "note_updated", "id": nid, "likes": 1, "liked": True}]
    assert ua == [{"type": "note_updated", "id": nid, "likes": 1}]  # 남에게는 내 상태 없음
    clock.advance(1500)
    b.send(type="note_like", id=nid)  # 다시 누르면 취소
    assert b.of("note_updated")[0]["likes"] == 0 and b.flush() == []
    clock.advance(1500)
    b.send(type="note_like", id=nid)
    assert b.of("note_updated")[0]["liked"] is True
    # 내 쪽지·없는 쪽지·이상한 id
    clock.advance(1500)
    a.send(type="note_like", id=nid)
    assert a.reasons() == ["own_note"]
    for bad in (99999, "1", None, True, -1, 1.5):
        clock.advance(1500)
        b.send(type="note_like", id=bad)
        assert b.reasons() == ["not_found"]
    # liked 는 다시 들어와도 유지
    again = Peer(c, b.key, sid=b.sid)
    assert again.welcome["notes"][0]["liked"] is True and again.welcome["notes"][0]["likes"] == 1
    a.close(), b.close(), again.close()


def test_like_daily_cap(mk, clock):
    c = mk(NOTE_LIKES_PER_DAY=2)
    a, b = Peer(c, new_key()), Peer(c, new_key())
    a.at(0, 0).add()
    nid = a.of("note_added")[0]["note"]["id"]
    for _ in range(3):
        clock.advance(1500)
        b.send(type="note_like", id=nid)
        b.flush() if _ < 2 else None
    assert b.reasons() == ["limit"]
    a.close(), b.close()


def test_like_requires_same_place(mk, clock):
    c = mk()
    a = Peer(c, new_key())
    a.at(0, 0).add()
    nid = a.of("note_added")[0]["note"]["id"]
    far = Peer(c, new_key(), place_id="stn-yeoksam")
    far.send(type="note_like", id=nid)
    assert far.reasons() == ["not_found"]
    a.close(), far.close()


# ---- '내 쪽지에 N명이 공감했어요' ----
def test_news_counts_only_new_likes_once(mk, clock):
    c = mk()
    author = Peer(c, new_key())
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    author.close()  # 쓴 사람이 떠난 사이
    likers = [Peer(c, new_key()) for _ in range(2)]
    for p in likers:
        clock.advance(1500)
        p.send(type="note_like", id=nid)
        p.flush()
    back = Peer(c, author.key)
    assert [n["likes"] for n in back.welcome["notes"]] == [2]
    assert back.flush()[0] == {"type": "note_news", "count": 2}
    back.close()
    again = Peer(c, author.key)  # 알린 뒤에는 조용
    assert again.flush() == []
    again.close()
    # 그 사이 늘어난 공감만
    third = Peer(c, new_key())
    third.send(type="note_like", id=nid)
    third.flush()
    third.close()
    last = Peer(c, author.key)
    assert last.flush()[0] == {"type": "note_news", "count": 1}
    for p in (*likers, last):
        p.close()


def test_news_not_repeated_when_author_watched_live(mk, clock):
    c = mk()
    author = Peer(c, new_key())
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    liker = Peer(c, new_key())
    liker.send(type="note_like", id=nid)
    liker.flush()
    assert author.of("note_updated")[0]["likes"] == 1
    author.close()
    back = Peer(c, author.key)
    assert back.flush() == []  # 이미 화면에서 본 공감은 소식에서 뺀다
    back.close(), liker.close()


def test_news_survives_unlike_without_negative(mk, clock):
    c = mk()
    author = Peer(c, new_key())
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    author.close()
    liker = Peer(c, new_key())
    liker.send(type="note_like", id=nid)
    liker.flush()
    clock.advance(1500)
    liker.send(type="note_like", id=nid)  # 취소
    liker.flush()
    back = Peer(c, author.key)
    assert back.flush() == []
    back.close(), liker.close()


# ---- 신고 ----
def test_report_three_distinct_people_hides(mk, clock):
    c = mk()
    author = Peer(c, new_key(), ip="10.0.0.9")
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    rs = [Peer(c, new_key(), ip=f"10.0.0.{i}") for i in range(3)]
    for r in rs:
        r.flush()
    rs[0].send(type="note_report", id=nid)
    assert rs[0].of("note_reported") == [{"type": "note_reported", "id": nid}]
    clock.advance(1500)
    rs[0].send(type="note_report", id=nid)  # 같은 사람 중복: 확인만 하고 세지 않음
    assert rs[0].of("note_reported")
    clock.advance(1500)
    rs[1].send(type="note_report", id=nid)
    rs[1].flush()
    assert not author.of("note_removed")  # 아직 2명
    clock.advance(1500)
    rs[2].send(type="note_report", id=nid)
    rs[2].flush()
    assert [(m["id"], m["reason"]) for m in author.of("note_removed")] == [(nid, "hidden")]
    assert "notes" not in Peer(c, new_key()).welcome  # 숨김은 새로 들어와도 안 보임
    # 숨긴 쪽지의 칸은 다시 쓸 수 있다
    clock.advance(1500)
    author.add("새로")
    assert author.of("note_added")
    for p in (author, *rs):
        p.close()


def test_duplicate_reports_never_hide(mk, clock):
    c = mk()
    author = Peer(c, new_key())
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    r = Peer(c, new_key(), ip="10.0.0.1")
    for _ in range(6):
        clock.advance(1500)
        r.send(type="note_report", id=nid)
        r.flush()
    assert not author.of("note_removed")
    author.close(), r.close()


def test_report_needs_distinct_connections_not_just_keys(mk, clock):
    c = mk()
    author = Peer(c, new_key(), ip="10.0.0.9")
    author.at(0, 0).add()
    nid = author.of("note_added")[0]["note"]["id"]
    rs = [Peer(c, new_key(), ip="10.0.0.1") for _ in range(4)]  # 열쇠만 여러 개, 접속은 하나
    for r in rs:
        clock.advance(1500)
        r.send(type="note_report", id=nid)
        r.flush()
    assert not author.of("note_removed")
    last = Peer(c, new_key(), ip="10.0.0.2")  # 다른 접속이 더해지면 숨김
    last.send(type="note_report", id=nid)
    last.flush()
    assert author.of("note_removed")
    for p in (author, last, *rs):
        p.close()


def test_report_own_and_cap(mk, clock):
    c = mk(NOTE_REPORTS_PER_DAY=1, **NO_LIMIT)
    a, b = Peer(c, new_key()), Peer(c, new_key())
    ids = []
    for i in range(2):
        clock.advance(1500)
        a.at(0, i).add()
        ids.append(a.of("note_added")[0]["note"]["id"])
    clock.advance(1500)
    a.send(type="note_report", id=ids[0])
    assert a.reasons() == ["own_note"]
    clock.advance(1500)
    b.send(type="note_report", id=ids[0])
    assert b.of("note_reported")
    clock.advance(1500)
    b.send(type="note_report", id=ids[1])
    assert b.reasons() == ["limit"]
    a.close(), b.close()


# ---- 초대 방: 쓰지도 보이지도 않음 ----
def test_invite_room_rejects_and_hides(mk, clock):
    from tests.room.test_invite import create, ij

    c = mk(INVITE_CAPACITY=3)
    key = new_key()
    pub = Peer(c, new_key())
    pub.at(0, 0).add()
    assert pub.of("note_added")
    inv = create(c).json()
    cm, ws, w, sid = ij(c, inv, collection_key=key)
    assert "notes" not in w
    ws.send_json({"type": "note_add", "text": "비밀", "collection_key": key})
    assert ws.receive_json() == {"type": "note_rejected", "reason": "unavailable"}
    clock.advance(1500)
    ws.send_json({"type": "note_like", "id": 1, "collection_key": key})
    assert ws.receive_json()["reason"] == "unavailable"
    ws.send_json({"type": "note_report", "id": 1, "collection_key": key})
    assert ws.receive_json()["reason"] == "unavailable"
    con = sqlite3.connect(c.app.state.settings.SQLITE_PATH)
    assert (
        con.execute("SELECT COUNT(*) FROM notes WHERE place_id LIKE 'invite:%'").fetchone()[0] == 0
    )
    cm.__exit__(None, None, None)
    pub.close()


# ---- 동시 요청 ----
def test_concurrent_same_tile_only_one_wins(mk):
    c = mk(**NO_LIMIT)
    ps = [Peer(c, new_key()) for _ in range(4)]
    for p in ps:
        p.at(2, 2)
    ts = [threading.Thread(target=p.add, args=("동시",)) for p in ps]
    [t.start() for t in ts]
    [t.join() for t in ts]
    msgs = [p.flush() for p in ps]
    # 한 장만 저장되고 모두에게 방송됐다. 나머지 3명은 자리 겹침으로 거절됐다
    assert all(sum(m["type"] == "note_added" for m in ms) == 1 for ms in msgs)
    assert (
        sorted(m["reason"] for ms in msgs for m in ms if m["type"] == "note_rejected")
        == ["tile_taken"] * 3
    )
    con = sqlite3.connect(c.app.state.settings.SQLITE_PATH)
    assert con.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 1
    for p in ps:
        p.close()


def test_concurrent_daily_limit_same_key(mk):
    c = mk(NOTE_DAILY_LIMIT=1, NOTE_DAILY_LIMIT_PER_IP=99)
    key = new_key()
    ps = [Peer(c, key) for _ in range(3)]  # 같은 열쇠, 서로 다른 연결
    for i, p in enumerate(ps):
        p.at(0, i)
    ts = [threading.Thread(target=p.add) for p in ps]
    [t.start() for t in ts]
    [t.join() for t in ts]
    for p in ps:
        p.flush()
    con = sqlite3.connect(c.app.state.settings.SQLITE_PATH)
    assert con.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 1
    for p in ps:
        p.close()


# ---- 저장소: 마이그레이션 반복·정리·개인정보 ----
def test_repo_migration_is_idempotent_and_additive(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE reports (id INTEGER PRIMARY KEY, text TEXT)")
    con.execute("INSERT INTO reports VALUES (1, '기존 제보')")
    con.commit()
    con.close()
    for _ in range(3):
        NotesRepo(path).close()
    con = sqlite3.connect(path)
    assert con.execute("SELECT text FROM reports").fetchall() == [("기존 제보",)]
    names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"notes", "note_likes", "note_reports", "note_posts", "note_actions"} <= names


def test_app_restart_keeps_notes(mk, make_client, now):
    c = mk()
    a = Peer(c, new_key())
    a.at(0, 0).add("남아 있어요")
    a.of("note_added")
    a.close()
    c2 = mk()  # 같은 DB 파일(tmp_path)을 쓰는 새 앱
    p = Peer(c2, new_key())
    assert [n["text"] for n in p.welcome["notes"]] == ["남아 있어요"]
    p.close()


def test_stored_rows_hold_hashes_only(mk):
    c = mk()
    key = new_key()
    a = Peer(c, key, ip="203.0.113.7")
    a.at(0, 0).add()
    a.of("note_added")
    con = sqlite3.connect(c.app.state.settings.SQLITE_PATH)
    dump = json.dumps(
        [list(r) for t in ("notes", "note_posts") for r in con.execute(f"SELECT * FROM {t}")]
    )
    assert key not in dump and "203.0.113.7" not in dump
    a.close()


def test_purge_removes_children(tmp_path):
    import asyncio

    repo = NotesRepo(tmp_path / "p.db")

    async def go():
        r = await repo.add("p", 0, 0, "t", "w1", "i1", "2026-12-14", 100, ttl=10, place_max=12,
                           limit_who=9, limit_ip=9)  # fmt: skip
        nid = r["note"]["id"]
        await repo.like("p", nid, "w2", "i2", "2026-12-14", 101, limit_who=9, limit_ip=9)
        await repo.report(
            "p", nid, "w3", "i3", "2026-12-14", 101, hide_count=3, limit_who=9, limit_ip=9
        )
        return await repo.purge(200)

    assert asyncio.run(go()) == [("p", 1)]
    for t in ("notes", "note_likes", "note_reports"):
        assert repo._conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == 0
    repo.close()

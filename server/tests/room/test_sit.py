"""벤치에 앉기 (ADR-048): 검증·브로드캐스트·스냅샷·자동 일어나기·좌석 1명."""

import json

import pytest

from app.room.tilemap import parse_tilemap
from tests.room.conftest import join, make_map

BENCH = {
    "id": 9, "name": "bench", "type": "decor_image", "x": 32, "y": 16, "width": 32, "height": 16,
}  # fmt: skip


def _objects(*spawns):
    objs = [
        {"id": 10 + i, "name": f"spawn_{i}", "type": "spawn", "x": sx * 16, "y": sy * 16}
        for i, (sx, sy) in enumerate(spawns)
    ]
    objs.append({"id": 3, "name": "board", "type": "board", "x": 0, "y": 64})
    objs.append(BENCH)
    return objs


@pytest.fixture
def bench_client(make_client, tmp_path):
    def build(*spawns):
        col = [0] * 25
        col[1 * 5 + 2] = col[1 * 5 + 3] = 1  # 벤치 밑동 (2,1)(3,1)
        p = tmp_path / "bench_map.json"
        p.write_text(json.dumps(make_map(collision=col, objects=_objects(*spawns))))
        return make_client(MAP_PATH=p)

    return build


def _close(*cms):
    for cm in cms:
        cm.__exit__(None, None, None)


def test_tilemap_parses_bench_base_tiles():
    tm = parse_tilemap(make_map(objects=_objects((2, 2))))
    assert tm.benches == frozenset({(2, 1), (3, 1)})
    assert tm.can_sit_at(2, 2) and tm.can_sit_at(3, 2)
    assert not tm.can_sit_at(2, 3) and not tm.can_sit_at(1, 2)


def test_sit_broadcast_and_snapshot(bench_client, clock):
    client = bench_client((2, 2), (3, 2))
    cm1, a, w1, sid1 = join(client, "a")
    assert w1["players"][0]["sitting"] is False
    cm2, b, _, _ = join(client, "b")
    a.receive_json(), a.receive_json()  # player_joined, capacity
    assert (w1["players"][0]["x"], w1["players"][0]["y"]) in {(2, 2), (3, 2)}
    a.send_json({"type": "sit"})
    for ws in (a, b):
        m = ws.receive_json()
        assert m["type"] == "player_sat" and m["sitting"] is True and m["session_id"] == sid1
        assert m["dir"] == "down"
    cm3, _, w3, _ = join(client, "c")  # 방이 차서 관람자로 입장해도 스냅샷은 같다
    assert next(p for p in w3["players"] if p["session_id"] == sid1)["sitting"] is True
    _close(cm3, cm2, cm1)


def test_sit_rejected_away_from_bench(client):
    cm, a, w, _ = join(client, "a")  # 기본 맵에는 벤치가 없다
    a.send_json({"type": "sit"})
    assert a.receive_json() == {"type": "sit_rejected", "reason": "no_bench"}
    _close(cm)


def test_one_per_seat_and_two_per_bench(bench_client):
    client = bench_client((2, 2), (3, 2))
    cm1, a, wa, _ = join(client, "a")
    cm2, b, wb, _ = join(client, "b")
    a.receive_json(), a.receive_json()
    a.send_json({"type": "sit"})
    assert a.receive_json()["type"] == "player_sat" and b.receive_json()["type"] == "player_sat"
    b.send_json({"type": "sit"})  # 서로 다른 칸이라 같은 벤치에 2명 가능
    assert a.receive_json()["type"] == "player_sat" and b.receive_json()["type"] == "player_sat"
    _close(cm2, cm1)


def test_same_seat_rejected(bench_client, clock):
    client = bench_client((2, 2), (3, 2))  # 두 스폰 모두 벤치 앞 좌석
    cm1, a, wa, _ = join(client, "a")
    cm2, b, wb, sid_b = join(client, "b")
    a.receive_json(), a.receive_json()
    pa = (wa["players"][0]["x"], wa["players"][0]["y"])
    pb = next((p["x"], p["y"]) for p in wb["players"] if p["session_id"] == sid_b)
    a.send_json({"type": "sit"})
    a.receive_json(), b.receive_json()
    clock.advance(500)
    b.send_json({"type": "move", "x": pa[0], "y": pa[1]})  # 서버는 칸 점유를 막지 않는다
    assert b.receive_json()["type"] == "player_moved" and pb != pa
    b.send_json({"type": "sit"})
    assert b.receive_json() == {"type": "sit_rejected", "reason": "taken"}
    _close(cm2, cm1)


def test_move_stands_up_and_stand_message(bench_client, clock):
    client = bench_client((2, 2))
    cm, a, _, sid = join(client, "a")
    a.send_json({"type": "sit"})
    assert a.receive_json()["sitting"] is True
    a.send_json({"type": "sit", "sitting": False})
    m = a.receive_json()
    assert m["type"] == "player_sat" and m["sitting"] is False
    a.send_json({"type": "sit"})
    a.receive_json()
    clock.advance(500)
    a.send_json({"type": "move", "x": 2, "y": 3})
    assert a.receive_json()["type"] == "player_moved"
    cm2, _, w2, _ = join(client, "b")
    assert next(p for p in w2["players"] if p["session_id"] == sid)["sitting"] is False
    _close(cm2, cm)


def test_appearance_keeps_sitting_and_reconnect(bench_client, clock):
    client = bench_client((2, 2))
    cm, a, _, sid = join(client, "a")
    a.send_json({"type": "sit"})
    a.receive_json()
    clock.advance(2000)
    a.send_json({"type": "appearance", "kind": "f", "color": 3})
    m = a.receive_json()
    assert m["type"] == "player_updated" and m["player"]["sitting"] is True
    cm2, _, w2, _ = join(client, "a", sid=sid)  # 같은 세션 재접속
    assert w2["players"][0]["sitting"] is True
    _close(cm2, cm)

import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_map(*, collision=None, objects=None, w=5, h=5) -> dict:
    col = collision if collision is not None else [0] * (w * h)
    if collision is None:
        col[1 * w + 1] = 1  # (1,1) 벽
    objs = (
        objects
        if objects is not None
        else [
            {"id": 1, "name": "spawn_1", "type": "spawn", "x": 0, "y": 0},
            {"id": 2, "name": "spawn_2", "type": "spawn", "x": 64, "y": 64},
            {"id": 3, "name": "board", "type": "board", "x": 32, "y": 32},
            {"id": 4, "name": "UMBRELLA", "type": "prop_stand", "x": 48, "y": 16},
        ]
    )
    return {
        "orientation": "orthogonal", "infinite": False, "width": w, "height": h,
        "tilewidth": 16, "tileheight": 16,
        "layers": [
            {"name": "ground", "type": "tilelayer", "data": [1] * (w * h)},
            {"name": "collision", "type": "tilelayer", "data": col},
            {"name": "objects", "type": "objectgroup", "objects": objs},
        ],
    }  # fmt: skip


class Clock:
    def __init__(self):
        self.ms = 1_000_000.0

    def __call__(self):
        return self.ms

    def advance(self, ms):
        self.ms += ms


@pytest.fixture
def map_path(tmp_path):
    p = tmp_path / "map.json"
    p.write_text(json.dumps(make_map()))
    return p


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make_client(tmp_path, map_path, clock):
    """create_app(+설정 덮어쓰기) → 컨텍스트 매니저로 TestClient 생성."""
    stack = []

    def factory(**overrides):
        kw = dict(
            _env_file=None, USE_FAKE_REDIS=True, SQLITE_PATH=tmp_path / "t.db",
            MAP_PATH=map_path, ROOM_CAPACITY=2, SPECTATOR_CAPACITY=1,
            BOARD_REFRESH_SECONDS=0,
        )  # fmt: skip
        kw.update(overrides)
        app = create_app(Settings(**kw), room_clock_ms=clock, room_seed=1)
        c = TestClient(app)
        c.__enter__()
        stack.append(c)
        return c

    yield factory
    for c in reversed(stack):
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    return make_client()


def new_sid() -> str:
    return str(uuid.uuid4())


def join(client, nickname="민수", sid=None, character=...):
    """연결 + join 후 (ws 컨텍스트, welcome 메시지, sid) 반환. 호출자가 __exit__ 한다."""
    sid = sid or new_sid()
    cm = client.websocket_connect("/ws/room")
    ws = cm.__enter__()
    msg = {"type": "join", "session_id": sid, "nickname": nickname}
    if character is not ...:  # ... 이면 character 필드 없이 보낸다(구버전 클라이언트)
        msg["character"] = character
    ws.send_json(msg)
    return cm, ws, ws.receive_json(), sid

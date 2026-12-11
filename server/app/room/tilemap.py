"""Tiled JSON 맵 로더 (docs/02-architecture.md §4.1, ADR-016).

`collision` 타일 레이어의 gid != 0 은 통과 불가, `objects` 레이어의 `type` 으로
spawn / board / prop_stand 를 구분한다. 오브젝트 좌표는 픽셀이며 /16 이 타일 좌표다.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from app.aggregator import PROP_ORDER

TILE_SIZE = 16
# 앉을 수 있는 decor (ADR-055). 돌 벤치 bench_stone 은 hanok_old_town (ADR-141),
# 포장마차 테이블 eul_table 은 alley_market 을지로 변형 (ADR-147),
# 사무실 책상 office_seat·회의 테이블 office_meet(모니터·테이블을 보고 앉음)·소파 office_sofa 는
# office_floor (T74, ADR-154)
SEAT_DECOR = frozenset(
    {
        "bench",
        "bench_metal",
        "bench_stone",
        "bus_stop",
        "eul_table",
        "office_seat",
        "office_meet",
        "office_sofa",
    }
)


class TilemapError(ValueError):
    """맵 파일이 §4.1 규칙을 어길 때."""


@dataclass(frozen=True)
class Tilemap:
    width: int
    height: int
    blocked: frozenset[tuple[int, int]]
    spawns: tuple[tuple[int, int], ...]
    board: tuple[int, int]
    stands: dict[str, tuple[int, int]]
    benches: frozenset[tuple[int, int]] = frozenset()  # 벤치 밑동 칸 (ADR-048)

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def is_walkable(self, x: int, y: int) -> bool:
        return self.in_bounds(x, y) and (x, y) not in self.blocked

    def can_sit_at(self, x: int, y: int) -> bool:
        """(x, y) 칸에 서서 위(벤치 쪽)를 보고 앉을 수 있는가: 바로 위 칸이 벤치 밑동 칸."""
        return (x, y - 1) in self.benches

    def spawn_points(self) -> list[tuple[int, int]]:
        return list(self.spawns)

    def board_tile(self) -> tuple[int, int]:
        return self.board

    def prop_stands(self) -> dict[str, tuple[int, int]]:
        return dict(self.stands)


def load_tilemap(path: Path) -> Tilemap:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise TilemapError(f"맵 파일을 읽을 수 없습니다: {path} ({e})") from e
    except json.JSONDecodeError as e:
        raise TilemapError(f"맵 파일이 올바른 JSON 이 아닙니다: {path} ({e})") from e
    try:
        return parse_tilemap(raw)
    except TilemapError as e:
        raise TilemapError(f"{path}: {e}") from None


def parse_tilemap(raw: dict) -> Tilemap:
    if not isinstance(raw, dict):
        raise TilemapError("최상위가 객체가 아닙니다")
    if raw.get("orientation") != "orthogonal":
        raise TilemapError("orientation 은 orthogonal 이어야 합니다")
    if raw.get("infinite"):
        raise TilemapError("infinite 맵은 지원하지 않습니다")
    if raw.get("tilewidth") != TILE_SIZE or raw.get("tileheight") != TILE_SIZE:
        raise TilemapError(f"타일 크기는 {TILE_SIZE}px 여야 합니다")
    width, height = raw.get("width"), raw.get("height")
    if not (isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0):
        raise TilemapError("width/height 가 올바르지 않습니다")

    layers = {
        layer.get("name"): layer for layer in raw.get("layers", []) if isinstance(layer, dict)
    }
    collision = layers.get("collision")
    if collision is None or collision.get("type") != "tilelayer":
        raise TilemapError("collision 타일 레이어가 없습니다")
    objects = layers.get("objects")
    if objects is None or objects.get("type") != "objectgroup":
        raise TilemapError("objects 오브젝트 레이어가 없습니다")

    data = collision.get("data")
    if collision.get("encoding") or not isinstance(data, list) or len(data) != width * height:
        raise TilemapError("collision 레이어 data 는 width*height 길이의 gid 배열이어야 합니다")
    blocked = frozenset(
        (i % width, i // width) for i, gid in enumerate(data) if gid not in (0, None)
    )

    spawns: list[tuple[int, int]] = []
    boards: list[tuple[int, int]] = []
    stands: dict[str, tuple[int, int]] = {}
    benches: set[tuple[int, int]] = set()
    for obj in objects.get("objects", []):
        kind = obj.get("type") or obj.get("class")
        if kind == "decor_image" and obj.get("name") in SEAT_DECOR:
            ox, oy, ow, oh = obj.get("x"), obj.get("y"), obj.get("width"), obj.get("height")
            if not all(isinstance(v, int | float) for v in (ox, oy, ow, oh)):
                raise TilemapError(f"{obj.get('name')} 오브젝트 좌표·크기가 숫자가 아닙니다")
            if ox % TILE_SIZE or oy % TILE_SIZE or ow % TILE_SIZE or oh % TILE_SIZE:
                raise TilemapError(f"{obj.get('name')} 오브젝트는 {TILE_SIZE}의 배수여야 합니다")
            base_y = int(oy + oh) // TILE_SIZE - 1
            for i in range(int(ow) // TILE_SIZE):
                benches.add((int(ox) // TILE_SIZE + i, base_y))
            continue
        if kind not in ("spawn", "board", "prop_stand"):
            continue
        label = f"오브젝트 {obj.get('name') or obj.get('id')}"
        px, py = obj.get("x"), obj.get("y")
        if not (isinstance(px, int | float) and isinstance(py, int | float)):
            raise TilemapError(f"{label}: 좌표가 숫자가 아닙니다")
        if px % TILE_SIZE or py % TILE_SIZE:
            raise TilemapError(f"{label}: 좌표는 {TILE_SIZE}의 배수여야 합니다 ({px}, {py})")
        tile = (int(px) // TILE_SIZE, int(py) // TILE_SIZE)
        if not (0 <= tile[0] < width and 0 <= tile[1] < height):
            raise TilemapError(f"{label}: 맵 밖입니다 {tile}")
        if kind == "spawn":
            if tile in blocked:
                raise TilemapError(f"{label}: spawn 이 통과 불가 타일 위에 있습니다 {tile}")
            spawns.append(tile)
        elif kind == "board":
            boards.append(tile)
        else:
            name = obj.get("name")
            if name not in PROP_ORDER:
                raise TilemapError(f"{label}: prop_stand name 은 gear_props 값이어야 합니다")
            if name in stands:
                raise TilemapError(f"{label}: prop_stand {name} 가 중복입니다")
            stands[name] = tile

    if not spawns:
        raise TilemapError("spawn 오브젝트가 하나도 없습니다")
    if len(boards) != 1:
        raise TilemapError(f"board 오브젝트는 정확히 1개여야 합니다 (현재 {len(boards)}개)")
    return Tilemap(width, height, blocked, tuple(spawns), boards[0], stands, frozenset(benches))


def check_common_rules(tm: Tilemap) -> None:
    """공통 규칙 중 서버가 시작 때 확인하는 것(ADR-100).

    모든 스폰이 서로, 그리고 게시판·거치대 옆 칸까지 걸어서 닿고, 벤치 앞 칸에 걸어 닿는다.
    스폰 8곳·이름판 자리 같은 맵 모양 규칙은 테스트가 고정한다.
    """
    from collections import deque

    start = tm.spawns[0]
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in seen and tm.is_walkable(*n):
                seen.add(n)
                q.append(n)
    for s in tm.spawns:
        if s not in seen:
            raise TilemapError(f"스폰 {s} 이 다른 스폰에서 걸어 도달할 수 없습니다")
    for label, (tx, ty) in [("board", tm.board), *tm.stands.items()]:
        if (tx, ty) not in seen and not any(
            (tx + dx, ty + dy) in seen for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
        ):
            raise TilemapError(f"{label}({tx},{ty}) 옆 칸에 걸어 도달할 수 없습니다")
    for bx, by in tm.benches:
        if not tm.is_walkable(bx, by + 1) or (bx, by + 1) not in seen:
            raise TilemapError(f"벤치 ({bx},{by}) 앞 칸에 걸어 도달할 수 없습니다")

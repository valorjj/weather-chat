/** 순수 로직: 벤치에 앉기 규칙 (ADR-048). 앉는 자세·좌표 상수와 '벤치를 향해 막힌 이동' 판정. */
import type { Tile } from './pathfind';

/** 앉았을 때 스프라이트 발 위치가 서 있을 때보다 위로 올라가는 px(벤치 좌석 높이에 맞춤) */
export const SEAT_RISE_PX = 18;
/** 앉은 스프라이트 depth: 벤치 그림 아래 가장자리(= 벤치 앞 칸 윗변 y)보다 1 크게 해 벤치 위에 그린다 */
export const SEAT_DEPTH_OFFSET = 1;

/** 앉는 decor 이름(서버 tilemap.SEAT_DECOR 와 같다). 사무실(office_floor, T74)의 책상·회의 테이블·소파가 더해졌다 */
const SEAT_DECOR: ReadonlySet<string> = new Set(['bench', 'bench_metal', 'bench_stone', 'eul_table', 'bus_stop', 'office_seat', 'office_meet', 'office_sofa']);
/** 그중 모니터·테이블을 보고 앉는(위쪽=북쪽을 보는 뒷모습) decor (ADR-154). 나머지는 정면(남쪽) 앉기 */
const NORTH_SEAT_DECOR: ReadonlySet<string> = new Set(['office_seat', 'office_meet']);

type SeatObj = { name?: string; type?: string; x?: number; y?: number; width?: number; height?: number };

/** 맵 objects의 벤치(decor_image name 'bench'·'bench_metal'(쇠 벤치, ADR-133)·'bench_stone'(돌 벤치, hanok_old_town ADR-141)·'eul_table'(포장마차 테이블 세트, 을지로 ADR-147)·'bus_stop')가 차지하는 밑동 칸(그림 맨 아랫줄)들. 서버 Tilemap.benches 와 같은 규칙. */
export function benchBaseTiles(objects: ReadonlyArray<SeatObj>, tileSize: number, only: ReadonlySet<string> = SEAT_DECOR): Tile[] {
  const out: Tile[] = [];
  for (const o of objects) {
    if (o.type !== 'decor_image' || !o.name || !only.has(o.name)) continue;
    const x = Math.floor((o.x ?? 0) / tileSize);
    const baseY = Math.floor(((o.y ?? 0) + (o.height ?? tileSize)) / tileSize) - 1;
    const cols = Math.max(1, Math.floor((o.width ?? tileSize) / tileSize));
    for (let i = 0; i < cols; i++) out.push({ x: x + i, y: baseY });
  }
  return out;
}

/** 위(북쪽)를 보고 앉는 앉는 칸(= 그 decor 밑동 바로 아래 칸)들. 사무실 책상·회의 테이블 (ADR-154) */
export function northSeatTiles(objects: ReadonlyArray<SeatObj>, tileSize: number): Tile[] {
  return benchBaseTiles(objects, tileSize, NORTH_SEAT_DECOR).map(seatTileFor);
}

/** (x, y) 앉는 칸이 위를 보고 앉는 칸인가 */
export function isNorthSeat(north: readonly Tile[], x: number, y: number): boolean {
  return north.some((t) => t.x === x && t.y === y);
}

/** (x, y)에 서서 위를 보면 앉을 수 있는가: 바로 위 칸이 벤치 밑동 칸 */
export function canSitAt(benches: readonly Tile[], x: number, y: number): boolean {
  return benches.some((b) => b.x === x && b.y === y - 1);
}

/** 벤치 밑동 칸을 눌렀을 때 앉으러 갈 칸(바로 아래) */
export function seatTileFor(bench: Tile): Tile {
  return { x: bench.x, y: bench.y + 1 };
}

/**
 * 벤치 쪽(위) 방향키가 막힌 상태로 계속 눌렸는지 센다. 연속 2회 또는 0.4초 이상이면 앉는다.
 * 오래된 기록(1.5초 넘게 끊김)·다른 입력은 reset 한다.
 */
export class SitIntent {
  private hits = 0;
  private since = 0;
  private last = 0;

  constructor(private readonly holdMs = 400, private readonly staleMs = 1500, private readonly hitCount = 2) {}

  /** 위쪽 이동이 벤치에 막혔을 때 호출. 앉아야 하면 true */
  blockedUp(now: number): boolean {
    if (this.hits === 0 || now - this.last > this.staleMs) {
      this.hits = 0;
      this.since = now;
    }
    this.hits += 1;
    this.last = now;
    return this.hits >= this.hitCount || now - this.since >= this.holdMs;
  }

  reset(): void {
    this.hits = 0;
  }
}

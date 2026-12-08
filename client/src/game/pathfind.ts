/** 순수 로직: 타일 격자 BFS 경로 탐색 (상하좌우 4방향). */
export interface Tile { x: number; y: number }

export interface Grid {
  cols: number;
  rows: number;
  /** 통과 불가이면 true (맵 collision 레이어 기준) */
  blocked: (x: number, y: number) => boolean;
}

const STEPS: readonly Tile[] = [
  { x: 0, y: -1 }, { x: 0, y: 1 }, { x: -1, y: 0 }, { x: 1, y: 0 },
];

export function inBounds(grid: Grid, x: number, y: number): boolean {
  return x >= 0 && y >= 0 && x < grid.cols && y < grid.rows;
}

/**
 * from → to 최단 경로. 반환값은 from을 제외하고 to를 포함한 타일 목록.
 * 같은 칸이거나 도달 불가(목적지가 막힘 포함)면 빈 배열.
 */
export function findPath(grid: Grid, from: Tile, to: Tile): Tile[] {
  if (from.x === to.x && from.y === to.y) return [];
  if (!inBounds(grid, to.x, to.y) || grid.blocked(to.x, to.y)) return [];
  const idx = (t: Tile) => t.y * grid.cols + t.x;
  const prev = new Map<number, number>();
  const seen = new Set<number>([idx(from)]);
  const queue: Tile[] = [from];
  for (let head = 0; head < queue.length; head++) {
    const cur = queue[head];
    for (const s of STEPS) {
      const nx = cur.x + s.x;
      const ny = cur.y + s.y;
      if (!inBounds(grid, nx, ny) || grid.blocked(nx, ny)) continue;
      const next = { x: nx, y: ny };
      const k = idx(next);
      if (seen.has(k)) continue;
      seen.add(k);
      prev.set(k, idx(cur));
      if (nx === to.x && ny === to.y) {
        const path: Tile[] = [];
        let c: number | undefined = k;
        const start = idx(from);
        while (c !== undefined && c !== start) {
          path.push({ x: c % grid.cols, y: Math.floor(c / grid.cols) });
          c = prev.get(c);
        }
        return path.reverse();
      }
      queue.push(next);
    }
  }
  return [];
}

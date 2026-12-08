/** 순수 로직: 방향·인접 판정·맵 데이터 변환. */
import type { Dir } from '../protocol';
import type { Grid, Tile } from './pathfind';

export const DIR_DELTA: Record<Dir, Tile> = {
  up: { x: 0, y: -1 }, down: { x: 0, y: 1 }, left: { x: -1, y: 0 }, right: { x: 1, y: 0 },
};

/** 인접 1칸 이동의 방향. 인접이 아니면 null */
export function dirFromDelta(dx: number, dy: number): Dir | null {
  if (dx === 0 && dy === -1) return 'up';
  if (dx === 0 && dy === 1) return 'down';
  if (dx === -1 && dy === 0) return 'left';
  if (dx === 1 && dy === 0) return 'right';
  return null;
}

/** 상하좌우로 인접(맨해튼 거리 1)한가 */
export function isAdjacent(a: Tile, b: Tile): boolean {
  return Math.abs(a.x - b.x) + Math.abs(a.y - b.y) === 1;
}

/** 타일 레이어 gid 2차원 배열(rows x cols)을 Grid로. gid != 0이면 통과 불가 */
export function gridFromGids(gids: number[][]): Grid {
  const rows = gids.length;
  const cols = rows ? gids[0].length : 0;
  return { cols, rows, blocked: (x, y) => (gids[y]?.[x] ?? 1) !== 0 };
}

/** 말풍선 텍스트: 최대 40자로 자른다 */
export function clampBubbleText(text: string, max = 40): string {
  const chars = Array.from(text.trim());
  return chars.length > max ? chars.slice(0, max).join('') : chars.join('');
}

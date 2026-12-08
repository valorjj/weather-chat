import { describe, expect, it } from 'vitest';
import { clampBubbleText, dirFromDelta, gridFromGids, isAdjacent } from './grid';
import { findPath } from './pathfind';
import { formatCountdown, formatRelativeTime } from './time';

const MAP = [
  '#####',
  '#...#',
  '#.#.#',
  '#...#',
  '#####',
].map((r) => Array.from(r).map((c) => (c === '#' ? 1 : 0)));
const grid = gridFromGids(MAP);

describe('findPath', () => {
  it('최단 경로를 돌아간다', () => {
    const p = findPath(grid, { x: 1, y: 2 }, { x: 3, y: 2 });
    expect(p.length).toBe(4);
    expect(p[p.length - 1]).toEqual({ x: 3, y: 2 });
    let cur = { x: 1, y: 2 };
    for (const s of p) {
      expect(isAdjacent(cur, s)).toBe(true);
      expect(grid.blocked(s.x, s.y)).toBe(false);
      cur = s;
    }
  });
  it('같은 칸·막힌 목적지·범위 밖은 빈 경로', () => {
    expect(findPath(grid, { x: 1, y: 1 }, { x: 1, y: 1 })).toEqual([]);
    expect(findPath(grid, { x: 1, y: 1 }, { x: 2, y: 2 })).toEqual([]);
    expect(findPath(grid, { x: 1, y: 1 }, { x: 9, y: 9 })).toEqual([]);
  });
  it('도달 불가면 빈 경로', () => {
    const g = gridFromGids([[0, 1, 0]]);
    expect(findPath(g, { x: 0, y: 0 }, { x: 2, y: 0 })).toEqual([]);
  });
});

describe('grid helpers', () => {
  it('dirFromDelta', () => {
    expect(dirFromDelta(0, -1)).toBe('up');
    expect(dirFromDelta(1, 0)).toBe('right');
    expect(dirFromDelta(1, 1)).toBeNull();
  });
  it('말풍선 40자 제한', () => {
    expect(Array.from(clampBubbleText('가'.repeat(50))).length).toBe(40);
    expect(clampBubbleText('  안녕  ')).toBe('안녕');
  });
});

describe('time', () => {
  const now = Date.parse('2026-12-08T12:00:00Z');
  it('상대 시간', () => {
    expect(formatRelativeTime('2026-12-08T11:59:30Z', now)).toBe('방금 전');
    expect(formatRelativeTime('2026-12-08T11:55:00Z', now)).toBe('5분 전');
    expect(formatRelativeTime('2026-12-08T09:00:00Z', now)).toBe('3시간 전');
    expect(formatRelativeTime('2026-12-06T12:00:00Z', now)).toBe('2일 전');
    expect(formatRelativeTime('garbage', now)).toBe('');
  });
  it('카운트다운', () => {
    expect(formatCountdown(245)).toBe('4:05');
    expect(formatCountdown(-3)).toBe('0:00');
  });
});

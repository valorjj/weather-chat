import { describe, expect, it } from 'vitest';
import { SitIntent, benchBaseTiles, canSitAt, seatTileFor } from './sit';

describe('benchBaseTiles', () => {
  it('32x16 벤치는 밑동 2칸, 높이 32면 맨 아랫줄', () => {
    expect(benchBaseTiles([{ type: 'decor_image', name: 'bench', x: 160, y: 144, width: 32, height: 16 }], 16))
      .toEqual([{ x: 10, y: 9 }, { x: 11, y: 9 }]);
    expect(benchBaseTiles([{ type: 'decor_image', name: 'bench', x: 16, y: 16, width: 16, height: 32 }], 16))
      .toEqual([{ x: 1, y: 2 }]);
  });
  it('쇠 벤치(bench_metal 64x16)도 4칸 밑동, 앉는 칸은 바로 아래 (ADR-133)', () => {
    const tiles = benchBaseTiles([{ type: 'decor_image', name: 'bench_metal', x: 128, y: 80, width: 64, height: 16 }], 16);
    expect(tiles).toEqual([8, 9, 10, 11].map((x) => ({ x, y: 5 })));
    expect(canSitAt(tiles, 9, 6)).toBe(true);
    expect(seatTileFor(tiles[3])).toEqual({ x: 11, y: 6 });
  });
  it('포장마차 테이블(eul_table 64x32)은 맨 아랫줄 의자 4칸이 앉는 자리, 앉는 칸은 바로 아래 (을지로, ADR-147)', () => {
    const tiles = benchBaseTiles([{ type: 'decor_image', name: 'eul_table', x: 224, y: 128, width: 64, height: 32 }], 16);
    expect(tiles).toEqual([{ x: 14, y: 9 }, { x: 15, y: 9 }, { x: 16, y: 9 }, { x: 17, y: 9 }]);
    expect(canSitAt(tiles, 15, 10)).toBe(true);
  });
  it('돌 벤치(bench_stone 32x16)는 밑동 2칸, 앉는 칸은 바로 아래 (hanok_old_town, ADR-141)', () => {
    const tiles = benchBaseTiles([{ type: 'decor_image', name: 'bench_stone', x: 96, y: 208, width: 32, height: 16 }], 16);
    expect(tiles).toEqual([{ x: 6, y: 13 }, { x: 7, y: 13 }]);
    expect(canSitAt(tiles, 7, 14)).toBe(true);
    expect(canSitAt(tiles, 7, 13)).toBe(false);
  });
  it('벤치가 아닌 오브젝트는 무시', () => {
    expect(benchBaseTiles([{ type: 'decor_image', name: 'trash_bin', x: 0, y: 0, width: 16, height: 16 }], 16)).toEqual([]);
    expect(benchBaseTiles([{ type: 'spawn', name: 'bench', x: 0, y: 0 }], 16)).toEqual([]);
  });
});

describe('canSitAt / seatTileFor', () => {
  const benches = [{ x: 10, y: 9 }, { x: 11, y: 9 }];
  it('밑동 칸 바로 아래에서만', () => {
    expect(canSitAt(benches, 10, 10)).toBe(true);
    expect(canSitAt(benches, 11, 10)).toBe(true);
    expect(canSitAt(benches, 12, 10)).toBe(false);
    expect(canSitAt(benches, 10, 11)).toBe(false);
  });
  it('벤치 칸의 앉는 자리는 바로 아래', () => {
    expect(seatTileFor({ x: 11, y: 9 })).toEqual({ x: 11, y: 10 });
  });
});

describe('SitIntent', () => {
  it('막힌 이동 1회는 앉지 않고 2회째 앉는다', () => {
    const s = new SitIntent();
    expect(s.blockedUp(1000)).toBe(false);
    expect(s.blockedUp(1120)).toBe(true);
  });
  it('오래 끊기면 다시 센다', () => {
    const s = new SitIntent();
    s.blockedUp(1000);
    expect(s.blockedUp(5000)).toBe(false);
  });
  it('reset 하면 처음부터', () => {
    const s = new SitIntent();
    s.blockedUp(1000);
    s.reset();
    expect(s.blockedUp(1100)).toBe(false);
  });
  it('0.4초 이상 누르면 횟수와 무관하게 앉는다', () => {
    const s = new SitIntent(400, 1500, 99);
    expect(s.blockedUp(1000)).toBe(false);
    expect(s.blockedUp(1300)).toBe(false);
    expect(s.blockedUp(1450)).toBe(true);
  });
});

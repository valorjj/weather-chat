import { describe, expect, it } from 'vitest';
import { CALM, CAT_CHANCE, FLEE_TILES, PIGEON_RANGE, animalSpots, basePlan, benchNeeded, catWish, hashSeed, isNightOutside, isWet, makeRng, nearTiles, pigeonCount, restMs, shouldFlee, timeSlot, walkableTiles } from './animals';
import { gridFromGids } from './grid';

const place = (i: number) => `place-${i}`;

describe('seed', () => {
  it('같은 장소·같은 시간대는 같은 구성, 다른 시간대는 달라질 수 있다', () => {
    expect(basePlan('station', 'gangnam', 5)).toEqual(basePlan('station', 'gangnam', 5));
    const seen = new Set(Array.from({ length: 40 }, (_, s) => JSON.stringify(basePlan('station', 'gangnam', s))));
    expect(seen.size).toBeGreaterThan(3);
  });
  it('난수는 결정적이고 0~1', () => {
    const a = makeRng(hashSeed('x')), b = makeRng(hashSeed('x'));
    for (let i = 0; i < 50; i++) { const v = a(); expect(v).toBe(b()); expect(v).toBeGreaterThanOrEqual(0); expect(v).toBeLessThan(1); }
  });
  it('시간대는 한국 시각 3시간 단위', () => {
    const t = Date.UTC(2026, 11, 10, 0, 0); // KST 09:00
    expect(timeSlot(t)).toBe(timeSlot(t + 2 * 3600_000));
    expect(timeSlot(t + 3 * 3600_000)).toBe(timeSlot(t) + 1);
  });
});

describe('마리 수·종류(템플릿별)', () => {
  const plans = (family: 'station' | 'alley' | 'park' | 'subway') => Array.from({ length: 400 }, (_, i) => basePlan(family, place(i), i % 8));
  it('지상은 비둘기 2~4마리', () => {
    for (const f of ['station', 'alley', 'park'] as const) {
      for (const p of plans(f)) { expect(p.basePigeons).toBeGreaterThanOrEqual(PIGEON_RANGE.min); expect(p.basePigeons).toBeLessThanOrEqual(PIGEON_RANGE.max); }
    }
  });
  it('승강장에는 비둘기가 0마리', () => {
    for (const p of plans('subway')) expect(p.basePigeons).toBe(0);
  });
  it('고양이는 0~1마리이고 비율이 지상 약 50%·승강장 약 70%, 털색 0~2', () => {
    const rate = (f: 'station' | 'subway') => plans(f).filter((p) => p.cat).length / 400;
    expect(Math.abs(rate('station') - CAT_CHANCE.ground)).toBeLessThan(0.1);
    expect(Math.abs(rate('subway') - CAT_CHANCE.subway)).toBeLessThan(0.1);
    for (const p of plans('station')) if (p.cat) expect([0, 1, 2]).toContain(p.cat.coat);
  });
  it('날씨가 바뀌어도 고양이 구성은 같다(비둘기 수만 바뀐다)', () => {
    const a = basePlan('park', 'p1', 3);
    expect(basePlan('park', 'p1', 3).cat).toEqual(a.cat);
  });
});

describe('날씨·밤 규칙', () => {
  it('밤에는 비둘기가 없다', () => {
    expect(pigeonCount('station', 4, { night: true, precip: 'none' })).toBe(0);
  });
  it('비·눈이 오면 절반(내림)으로 줄고, 맑으면 그대로', () => {
    expect(pigeonCount('station', 4, { night: false, precip: 'rain' })).toBe(2);
    expect(pigeonCount('alley', 3, { night: false, precip: 'snow' })).toBe(1);
    expect(pigeonCount('park', 2, { night: false, precip: 'heavy_rain' })).toBe(1);
    expect(pigeonCount('station', 4, CALM)).toBe(4);
  });
  it('승강장은 실내라 날씨·밤 영향이 없다', () => {
    const rainyNight = { night: true, precip: 'heavy_rain' } as const;
    expect(isWet('subway', rainyNight)).toBe(false);
    expect(isNightOutside('subway', rainyNight)).toBe(false);
    expect(isWet('station', rainyNight)).toBe(true);
    expect(isNightOutside('station', rainyNight)).toBe(true);
    expect(pigeonCount('subway', 4, CALM)).toBe(0);
  });
  it('고양이: 비면 웅크리기, 밤에는 벤치 잠 없음', () => {
    const rng = makeRng(1);
    for (let i = 0; i < 30; i++) expect(catWish(rng, { wet: true, night: false, benchFree: true })).toBe('sleep');
    const r2 = makeRng(2);
    for (let i = 0; i < 200; i++) expect(catWish(r2, { wet: false, night: true, benchFree: true })).not.toBe('bench');
    const r3 = makeRng(3);
    for (let i = 0; i < 200; i++) expect(catWish(r3, { wet: false, night: false, benchFree: false })).not.toBe('bench');
  });
  it('움직임 줄이기면 쉬는 시간이 길어진다', () => {
    expect(restMs(() => 0.5, 1000, 3000, true)).toBeGreaterThan(restMs(() => 0.5, 1000, 3000, false) * 2);
  });
});

describe('도망 판정', () => {
  it('약 2칸 안이면 난다', () => {
    expect(shouldFlee({ x: 5, y: 5 }, [{ x: 7, y: 5 }])).toBe(true);
    expect(shouldFlee({ x: 5, y: 5 }, [{ x: 7, y: 6 }])).toBe(false); // 약 2.24칸
    expect(shouldFlee({ x: 5, y: 5 }, [{ x: 9, y: 9 }])).toBe(false);
    expect(shouldFlee({ x: 5, y: 5 }, [])).toBe(false);
    expect(FLEE_TILES).toBeCloseTo(2.2);
  });
  it('여럿 중 하나만 가까워도 난다', () => {
    expect(shouldFlee({ x: 0, y: 0 }, [{ x: 9, y: 9 }, { x: 1, y: 1 }])).toBe(true);
  });
});

describe('걷기 가능 칸·장소', () => {
  // 6x5: 위 벽, 가운데 기둥(2,2), 횡단보도 구역 제외
  const gids = [
    [1, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 0, 0],
    [0, 0, 1, 0, 0, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 1],
  ];
  const grid = gridFromGids(gids);
  it('충돌 칸과 제외 구역은 뺀다', () => {
    const w = walkableTiles(grid, [], 16);
    expect(w).toHaveLength(6 * 3 - 1);
    expect(w.some((t) => t.x === 2 && t.y === 2)).toBe(false);
    expect(w.every((t) => !grid.blocked(t.x, t.y))).toBe(true);
    const ex = walkableTiles(grid, [{ x: 64, y: 16, w: 32, h: 48 }], 16); // x 4~5 열(+왼쪽 여유 1칸)
    expect(ex.some((t) => t.x >= 3)).toBe(false);
  });
  it('피신처·가로등·벤치를 맵 오브젝트에서 뽑는다', () => {
    const objs = [
      { type: 'decor_image', name: 'bus_stop', x: 0, y: 16, width: 32, height: 32 },
      { type: 'decor_image', name: 'bench', x: 64, y: 32, width: 32, height: 16 },
      { type: 'decor_image', name: 'streetlight', x: 80, y: 16, width: 16, height: 32 },
      { type: 'decor_image', name: 'trash_bin', x: 0, y: 48, width: 16, height: 16 },
    ];
    const s = animalSpots(objs, grid, 16);
    expect(s.benches).toEqual([{ x: 4, y: 2 }, { x: 5, y: 2 }]);
    expect(s.shelter.length).toBeGreaterThan(0);
    expect(s.shelter.every((t) => !grid.blocked(t.x, t.y) && t.x <= 1)).toBe(true);
    expect(s.light.every((t) => !grid.blocked(t.x, t.y))).toBe(true);
    expect(s.light.length).toBeGreaterThan(0);
  });
  it('쇠 벤치(bench_metal)도 고양이가 올라가는 벤치로 센다 (ADR-133)', () => {
    const s = animalSpots([{ type: 'decor_image', name: 'bench_metal', x: 64, y: 32, width: 32, height: 16 }], grid, 16);
    expect(s.benches).toEqual([{ x: 4, y: 2 }, { x: 5, y: 2 }]);
  });
  it('돌 벤치·청사초롱·담 밑을 고양이·비둘기 자리로 센다 (hanok_old_town, ADR-141)', () => {
    const big = { cols: 30, rows: 20, blocked: (x: number, y: number) => y < 5 || x === 0 || x === 29 || y === 19 };
    const s = animalSpots([
      { type: 'decor_image', name: 'bench_stone', x: 96, y: 208, width: 32, height: 16 },
      { type: 'decor_image', name: 'hanok_lantern', x: 144, y: 144, width: 32, height: 48 },
      { type: 'decor_image', name: 'hanok_wall_v0', x: 0, y: 0, width: 480, height: 64 },
    ], big, 16);
    expect(s.benches).toEqual([{ x: 6, y: 13 }, { x: 7, y: 13 }]);
    expect(s.light.length).toBeGreaterThan(0);
    expect(s.shelter.length).toBe(28); // 담 밑 첫 줄(5행) 1~28열
    expect(s.shelter.every((t) => t.y === 5 && t.x >= 1 && t.x <= 28)).toBe(true);
  });
  it('화단 앞 칸을 고양이 자리(beds)로 센다. 막힌 칸은 뺀다 (modern_cbd, T69)', () => {
    const big = { cols: 30, rows: 20, blocked: (x: number, y: number) => y < 5 || x === 0 || x === 29 || y === 19 || (y === 7 && x >= 6 && x <= 13) };
    const s = animalSpots([{ type: 'decor_image', name: 'cbd_planter_128', x: 96, y: 96, width: 128, height: 32 }], big, 16);
    expect(s.beds).toHaveLength(8);
    expect(s.beds.every((t) => t.y === 8 && t.x >= 6 && t.x <= 13)).toBe(true);
    expect(animalSpots([], big, 16).beds).toEqual([]);
  });
  it('벤치 좌석 칸에 누가 서면 자던 고양이가 내려온다', () => {
    expect(benchNeeded({ x: 4, y: 2 }, [{ x: 4, y: 3 }])).toBe(true);
    expect(benchNeeded({ x: 4, y: 2 }, [{ x: 5, y: 3 }, { x: 4, y: 4 }])).toBe(false);
  });
  it('nearTiles', () => {
    const ts = [{ x: 0, y: 0 }, { x: 2, y: 0 }, { x: 5, y: 5 }];
    expect(nearTiles(ts, { x: 0, y: 0 }, 3)).toEqual([{ x: 0, y: 0 }, { x: 2, y: 0 }]);
    expect(nearTiles(ts, { x: 0, y: 0 }, 3, 1)).toEqual([{ x: 2, y: 0 }]);
  });
});

import gangnam from '../../public/assets/maps/gangnam_plaza.json';
import { describe, expect, it } from 'vitest';
import { parseMapFeatures, pointInRect, tileInRect, type TiledObj } from './mapFeatures';

const raw = gangnam;
const objs = raw.layers.find((l) => l.name === 'objects')!.objects as TiledObj[];

describe('parseMapFeatures: 강남 맵은 코드에 박혀 있던 옛 값과 같다 (ADR-088)', () => {
  const f = parseMapFeatures(objs);
  it('billboard', () => expect(f.billboard).toEqual({ x: 362, y: 2, w: 116, h: 36 }));
  it('lanes (위 차선 서쪽·정류장 정차, 아래 차선 동쪽)', () => {
    expect(f.lanes).toEqual([
      { y: 13 * 16 - 14, dir: -1, speed: 34, gapMs: [9000, 17000], stopX: 21.5 * 16 - 96 / 2 },
      { y: 15 * 16 - 12, dir: 1, speed: 30, gapMs: [12000, 20000] },
    ]);
  });
  it('place_sign 슬롯: 위쪽 외벽 앞 가운데 (152,0) 176x66 (ADR-119), 전광판(362,2)과 겹치지 않는다', () => {
    expect(f.placeSign).toEqual({ x: 152, y: 0, w: 176, h: 66 });
    expect(f.placeSign!.x + f.placeSign!.w).toBeLessThanOrEqual(f.billboard!.x);
  });
  it('crosswalk 13~16열·12~16행', () => expect(f.crosswalk).toEqual({ x: 13 * 16, y: 12 * 16, w: 4 * 16, h: 5 * 16 }));
  it('taxi bay 2~5열·9~11행, 정면 택시는 12행 윗변에서 차선에 든다', () => {
    expect(f.taxiBay).toEqual({ x: 2 * 16, y: 9 * 16, w: 4 * 16, h: 3 * 16, laneFrontY: 12 * 16 });
    // 베이 안 주차 자리(taxi 오브젝트)는 차선 앞 차 한 대(32px) 위
    const slots = objs.filter((o) => o.type === 'decor_image' && o.name === 'taxi');
    expect(slots.length).toBeGreaterThan(0);
    for (const s of slots) expect(f.taxiBay!.laneFrontY - (s.y ?? 0)).toBe(32);
  });
});

describe('place_sign 슬롯은 기존 장식(decor_image)을 가리지 않는다 (R7)', () => {
  const slot = parseMapFeatures(objs).placeSign!;
  it('외벽 줄·발밑 띠(바닥)를 뺀 모든 decor_image와 겹치지 않는다', () => {
    const hit = objs.filter((o) => o.type === 'decor_image' && o.name !== 'foot_strip' && o.name !== 'street_row').filter((o) => {
      const x = o.x ?? 0, y = o.y ?? 0, w = o.width ?? 0, h = o.height ?? 0;
      return x < slot.x + slot.w && x + w > slot.x && y < slot.y + slot.h && y + h > slot.y;
    });
    expect(hit.map((o) => `${o.name}@${o.x},${o.y}`)).toEqual([]);
  });
  it('슬롯은 외벽(0~64) 앞 맨 위~발밑 띠 2px(y66): 걷는 보도 칸(8행 이하)을 덮지 않는다', () => {
    expect(slot.y).toBe(0);
    expect(slot.y + slot.h).toBe(66);
  });
});

describe('parseMapFeatures: 없거나 잘못된 오브젝트', () => {
  it('오브젝트가 없으면 모두 꺼진다', () => {
    expect(parseMapFeatures([{ type: 'spawn', x: 0, y: 0 }])).toEqual({ billboard: null, lanes: [], crosswalk: null, taxiBay: null, placeSign: null, entranceSign: null, windows: [] });
  });
  it('필수 필드가 빠지거나 값이 이상하면 무시한다', () => {
    const f = parseMapFeatures([
      { type: 'bus_lane', y: 10, properties: [{ name: 'dir', value: 2 }, { name: 'speed', value: 30 }, { name: 'gap_min', value: 1 }, { name: 'gap_max', value: 2 }] },
      { type: 'bus_lane', y: 10, properties: [{ name: 'dir', value: 1 }, { name: 'speed', value: 30 }, { name: 'gap_min', value: 5 }, { name: 'gap_max', value: 2 }] },
      { type: 'taxi_bay', x: 0, y: 0, width: 16, height: 16 }, // lane_front_y 없음
      { type: 'billboard', x: 0, y: 0, width: 0, height: 10 },
    ]);
    expect(f).toEqual({ billboard: null, lanes: [], crosswalk: null, taxiBay: null, placeSign: null, entranceSign: null, windows: [] });
  });
  it('차선은 y 오름차순, 동쪽 차선의 stop_x는 무시, 풀린 객체 properties도 받는다', () => {
    const f = parseMapFeatures([
      { type: 'bus_lane', y: 50, properties: { dir: 1, speed: 20, gap_min: 1, gap_max: 2, stop_x: 99 } },
      { type: 'bus_lane', y: 10, properties: { dir: -1, speed: 20, gap_min: 1, gap_max: 2, stop_x: 99 } },
    ]);
    expect(f.lanes.map((l) => l.y)).toEqual([10, 50]);
    expect(f.lanes[0].stopX).toBe(99);
    expect(f.lanes[1].stopX).toBeUndefined();
  });
  it('taxi_every(2 이상)는 택시 섞는 차선, 1 이하·없음은 버스만 (modern_cbd, T69)', () => {
    const lane = (extra: Record<string, unknown>) => parseMapFeatures([{ type: 'bus_lane', y: 80, properties: { dir: -1, speed: 34, gap_min: 1, gap_max: 2, ...extra } }]).lanes[0];
    expect(lane({ taxi_every: 3 }).taxiEvery).toBe(3);
    expect(lane({ taxi_every: 1 }).taxiEvery).toBeUndefined();
    expect(lane({}).taxiEvery).toBeUndefined();
  });
});

describe('rect helpers', () => {
  const r = { x: 208, y: 192, w: 64, h: 80 };
  it('tileInRect는 13~16열·12~16행만 참 (옛 crosswalkBusy와 같다)', () => {
    for (let tx = 0; tx < 30; tx++) for (let ty = 0; ty < 20; ty++) {
      expect(tileInRect(tx, ty, r, 16)).toBe(tx >= 13 && tx <= 16 && ty >= 12 && ty <= 16);
    }
  });
  it('pointInRect는 여유만큼 넓게 (전광판 탭 4px)', () => {
    const b = { x: 362, y: 2, w: 116, h: 36 };
    expect(pointInRect(358, 0, b, 4)).toBe(true);
    expect(pointInRect(357, 0, b, 4)).toBe(false);
    expect(pointInRect(481, 41, b, 4)).toBe(true);
    expect(pointInRect(482, 41, b, 4)).toBe(false);
    expect(pointInRect(481, 42, b, 4)).toBe(false);
    expect(pointInRect(0, 0, b)).toBe(false);
  });
});

describe('parseMapFeatures: window (사무실 통창, T74)', () => {
  it('window 오브젝트를 모두 읽고, 크기가 이상한 것은 뺀다', () => {
    const f = parseMapFeatures([
      { type: 'window', x: 8, y: 12, width: 464, height: 58 },
      { type: 'window', x: 0, y: 0, width: 0, height: 10 },
      { type: 'window', x: 'a' as unknown as number, y: 0, width: 5, height: 5 },
    ]);
    expect(f.windows).toEqual([{ x: 8, y: 12, w: 464, h: 58 }]);
  });
});

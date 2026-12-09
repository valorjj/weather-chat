import { describe, expect, it } from 'vitest';
import { BAY_SLOT_Y, LANE_FRONT_Y, TAXI_FRONT, laneClear } from './taxi';

describe('taxi stand', () => {
  it('leaves the bay only when no vehicle is near the stand in the lane', () => {
    expect(laneClear(32, [])).toBe(true);
    expect(laneClear(32, [{ x: 300, w: 96 }])).toBe(true); // 멀리 있는 버스
    expect(laneClear(32, [{ x: 0, w: 96 }])).toBe(false); // 승강장 앞을 지나는 버스
    expect(laneClear(32, [{ x: 150, w: 48 }])).toBe(true);
    expect(laneClear(32, [{ x: 100, w: 48 }])).toBe(false);
  });

  it('parks inside the road bay one body-length above the lane', () => {
    expect(LANE_FRONT_Y - BAY_SLOT_Y).toBe(TAXI_FRONT); // 베이 자리에서 차선까지 정확히 차 한 대 길이
    expect(BAY_SLOT_Y % 16).toBe(0);
  });
});

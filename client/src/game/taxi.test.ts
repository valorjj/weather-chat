import { describe, expect, it } from 'vitest';
import { laneClear } from './taxi';

describe('taxi stand', () => {
  it('leaves the bay only when no vehicle is near the stand in the lane', () => {
    expect(laneClear(32, [])).toBe(true);
    expect(laneClear(32, [{ x: 300, w: 96 }])).toBe(true); // 멀리 있는 버스
    expect(laneClear(32, [{ x: 0, w: 96 }])).toBe(false); // 승강장 앞을 지나는 버스
    expect(laneClear(32, [{ x: 150, w: 48 }])).toBe(true);
    expect(laneClear(32, [{ x: 100, w: 48 }])).toBe(false);
  });
});

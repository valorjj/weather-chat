import { describe, expect, it } from 'vitest';
import { CBD_LIT_CHANCE, LIT_CHANCE, bakedGlowKey, cbdWallVariant, facadeWindows, findWindows, windowsOf, hash32, isGlass, litPixels, mergeWindows, pickLit, type WindowRect } from './buildingLights';

/** w×h 투명 그림에 사각형 칸을 칠한다 */
function img(w: number, h: number, rects: [number, number, number, number, number[]][]): Uint8ClampedArray {
  const d = new Uint8ClampedArray(w * h * 4);
  for (const [x0, y0, x1, y1, c] of rects) {
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const k = (y * w + x) * 4; d[k] = c[0]; d[k + 1] = c[1]; d[k + 2] = c[2]; d[k + 3] = 255; }
  }
  return d;
}
const GLASS = [64, 104, 120];
const SKY = [200, 215, 240];

describe('창문 유리 판정', () => {
  it('청록·하늘색 유리는 창문, 벽·차양·투명은 아니다', () => {
    expect(isGlass(64, 104, 120, 255)).toBe(true); // 어두운 청록 유리
    expect(isGlass(136, 200, 232, 255)).toBe(true); // 밝은 하늘색 유리
    expect(isGlass(184, 64, 48, 255)).toBe(false); // 붉은 벽돌
    expect(isGlass(136, 120, 120, 255)).toBe(false); // 회색 벽
    expect(isGlass(40, 144, 64, 255)).toBe(false); // 초록 차양
    expect(isGlass(64, 104, 120, 0)).toBe(false); // 투명
  });
});

describe('창문 덩어리 묶기', () => {
  it('떨어진 유리 사각형을 각각 하나의 창으로 묶고 위→아래, 왼→오른 순', () => {
    const d = img(60, 40, [[30, 28, 40, 36, GLASS], [5, 28, 15, 36, GLASS]]);
    const r = findWindows(d, 60, 40);
    expect(r.map((x) => [x.x0, x.y0, x.x1, x.y1])).toEqual([[5, 28, 15, 36], [30, 28, 40, 36]]);
  });
  it('반사 줄무늬 틈(2칸 이하)은 한 창으로 메운다', () => {
    const d = img(40, 40, [[5, 28, 10, 36, GLASS], [13, 28, 18, 36, GLASS]]); // 틈 2칸
    expect(findWindows(d, 40, 40)).toHaveLength(1);
    const d2 = img(40, 40, [[5, 28, 10, 36, GLASS], [16, 28, 21, 36, GLASS]]); // 틈 5칸
    expect(findWindows(d2, 40, 40)).toHaveLength(2);
  });
  it('minY 위(하늘)와 얇은 띠·너무 넓은 덩어리는 제외한다', () => {
    const sky = img(60, 40, [[5, 2, 20, 12, SKY]]);
    expect(findWindows(sky, 60, 40)).toHaveLength(0);
    const above = img(60, 40, [[5, 10, 20, 20, GLASS]]); // minY(26) 위
    expect(findWindows(above, 60, 40)).toHaveLength(0);
    const band = img(100, 40, [[0, 28, 80, 31, GLASS]]); // 얇은 차양 띠
    expect(findWindows(band, 100, 40)).toHaveLength(0);
    const wide = img(100, 40, [[0, 28, 70, 38, GLASS]]); // 너비 71 > 56
    expect(findWindows(wide, 100, 40)).toHaveLength(0);
  });
  it('큰 유리(진열창·문)와 작은 창을 구분한다', () => {
    const d = img(80, 40, [[2, 28, 35, 38, GLASS], [40, 28, 47, 36, GLASS]]);
    const r = findWindows(d, 80, 40);
    expect(r.map((x) => x.big)).toEqual([true, false]);
  });
});

describe('켜질 창의 결정적 선택', () => {
  const rects: WindowRect[] = Array.from({ length: 40 }, (_, i) => ({ x0: i * 10, y0: 30, x1: i * 10 + 6, y1: 40, area: 77, big: i % 4 === 0 }));
  it('같은 장소 = 같은 결과, 다른 장소 = 다른 결과', () => {
    expect(pickLit(rects, 'gangnam')).toEqual(pickLit(rects, 'gangnam'));
    expect(pickLit(rects, 'gangnam')).not.toEqual(pickLit(rects, 'suwon'));
  });
  it('작은 창은 대략 절반, 큰 유리는 대부분 켜진다', () => {
    const lit = pickLit(rects, 'gangnam');
    const small = lit.filter((_, i) => !rects[i].big);
    const big = lit.filter((_, i) => rects[i].big);
    const ratio = small.filter(Boolean).length / small.length;
    expect(ratio).toBeGreaterThan(0.3);
    expect(ratio).toBeLessThan(0.7);
    expect(big.filter(Boolean).length / big.length).toBeGreaterThanOrEqual(0.6);
  });
  it('해시는 32비트 부호 없는 정수', () => {
    expect(hash32('a')).toBeGreaterThanOrEqual(0);
    expect(hash32('a')).toBeLessThan(2 ** 32);
    expect(hash32('a')).not.toBe(hash32('b'));
  });
  it('켜진 창의 칸만 모은다', () => {
    const r: WindowRect[] = [{ x0: 1, y0: 1, x1: 2, y1: 2, area: 4, big: true }, { x0: 5, y0: 5, x1: 6, y1: 5, area: 2, big: false }];
    expect(litPixels(r, [true, false], 10).map((p) => p.idx)).toEqual([11, 12, 21, 22]);
    expect(litPixels(r, [false, false], 10)).toEqual([]);
  });
});

describe('공원 원경 창문 표 (R14)', () => {
  it('변형마다 빌딩 창문 칸이 있고 하늘·물 영역(y 29 이후)에는 없다', () => {
    for (const v of [0, 1, 2]) {
      const t = facadeWindows(`decor_park_far_v${v}`);
      expect(t.length).toBeGreaterThan(100);
      for (const [x0, y0, x1, y1] of t) { expect(x0).toBeGreaterThanOrEqual(0); expect(x1).toBeLessThan(480); expect(y0).toBeGreaterThanOrEqual(5); expect(y1).toBeLessThanOrEqual(28); }
    }
    expect(facadeWindows('decor_park_far_v9')).toEqual([]);
  });
  it('색 판정(하늘·물이 유리색으로 잡힘)을 쓰지 않고 표만 쓴다', () => {
    const w = 480, h = 64, data = new Uint8ClampedArray(w * h * 4);
    for (let i = 0; i < w * h; i++) { data[i * 4] = 100; data[i * 4 + 1] = 160; data[i * 4 + 2] = 210; data[i * 4 + 3] = 255; } // 온통 물색(유리색 판정이면 크게 잡힘)
    expect(windowsOf('decor_park_far_v0', data, w, h)).toHaveLength(facadeWindows('decor_park_far_v0').length);
  });
});

describe('외벽 표 합치기', () => {
  it('변형 이름 → 외벽(0·3 같은 외벽), 모르는 이름은 빈 표', () => {
    expect(facadeWindows('decor_street_row')).toEqual(facadeWindows('decor_street_row_v3'));
    expect(facadeWindows('decor_street_row_v1')).toEqual(facadeWindows('decor_street_row_v4'));
    expect(facadeWindows('decor_street_row_v1')).not.toEqual(facadeWindows('decor_street_row'));
    expect(facadeWindows('decor_street_row_v9')).toEqual([]);
    expect(facadeWindows('decor_bench')).toEqual([]);
  });
  it('표와 겹치는 자동 창은 표가 이기고 나머지는 남는다', () => {
    const auto: WindowRect[] = [{ x0: 10, y0: 30, x1: 14, y1: 40, area: 40, big: false }, { x0: 100, y0: 30, x1: 108, y1: 40, area: 80, big: false }];
    const m = mergeWindows(auto, [[8, 28, 20, 45]]);
    expect(m).toHaveLength(2);
    expect(m.find((r) => r.x0 === 8)?.big).toBe(false); // 13x18=234 < 330
    expect(m.find((r) => r.x0 === 100)).toBeDefined();
  });
});

describe('구운 밤 불빛 외벽 (hanok_old_town, T68)', () => {
  it('hanok_wall_v{n} 텍스처는 hanok_glow_v{n} 덧그림을 쓰고, 다른 그림은 창문 계산을 쓴다', () => {
    expect(bakedGlowKey('decor_hanok_wall_v0')).toBe('decor_hanok_glow_v0');
    expect(bakedGlowKey('decor_hanok_wall_v2')).toBe('decor_hanok_glow_v2');
    expect(bakedGlowKey('decor_street_row_v1')).toBeNull();
    expect(bakedGlowKey('decor_park_far_v0')).toBeNull();
    expect(bakedGlowKey('decor_hanok_wall')).toBeNull();
    expect(bakedGlowKey('decor_alley_row_v3')).toBe('decor_alley_glow_v3'); // 을지로 레트로 골목(T70)
    expect(bakedGlowKey('decor_alley_row_v0')).toBeNull();
  });
});

describe('modern_cbd 외벽 창문 (T69)', () => {
  it('변형별 도구가 만든 창문 칸 표를 쓰고(480x64 안, 색 판정 없음), 모르는 변형은 빈 목록', () => {
    expect(cbdWallVariant('decor_cbd_wall_v2')).toBe(2);
    expect(cbdWallVariant('decor_cbd_ground_v2')).toBeNull();
    for (let v = 0; v < 3; v++) {
      const t = facadeWindows(`decor_cbd_wall_v${v}`);
      expect(t.length).toBeGreaterThan(50);
      for (const [x0, y0, x1, y1] of t) { expect(x0).toBeGreaterThanOrEqual(0); expect(y0).toBeGreaterThanOrEqual(0); expect(x1).toBeLessThan(480); expect(y1).toBeLessThan(64); expect(x1).toBeGreaterThanOrEqual(x0); }
      // 색 판정은 건너뛰고 표만(창이 아닌 푸른 칸을 켜지 않는다)
      const w = 480, h = 64;
      const data = img(w, h, [[0, 30, 479, 60, GLASS]]);
      expect(windowsOf(`decor_cbd_wall_v${v}`, data, w, h)).toHaveLength(t.length);
    }
    expect(facadeWindows('decor_cbd_wall_v9')).toEqual([]);
  });
  it('오피스 외벽은 작은 창을 더 많이 켠다(야근), 켜질 확률은 장소마다 결정적', () => {
    const rects: WindowRect[] = Array.from({ length: 400 }, (_, i) => ({ x0: i * 3, y0: 10, x1: i * 3 + 5, y1: 15, area: 36, big: false }));
    const base = pickLit(rects, 'office-pangyo').filter(Boolean).length;
    const cbd = pickLit(rects, 'office-pangyo', CBD_LIT_CHANCE).filter(Boolean).length;
    expect(cbd).toBeGreaterThan(base);
    expect(cbd / 400).toBeGreaterThan(CBD_LIT_CHANCE.small - 0.08);
    expect(cbd / 400).toBeLessThan(CBD_LIT_CHANCE.small + 0.08);
    expect(base / 400).toBeLessThan(LIT_CHANCE.small + 0.08);
    expect(pickLit(rects, 'office-pangyo', CBD_LIT_CHANCE)).toEqual(pickLit(rects, 'office-pangyo', CBD_LIT_CHANCE));
    expect(pickLit(rects, 'office-gasan', CBD_LIT_CHANCE)).not.toEqual(pickLit(rects, 'office-pangyo', CBD_LIT_CHANCE));
  });
});

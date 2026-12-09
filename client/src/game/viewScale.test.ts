import { describe, expect, it } from 'vitest';
import { clampLabel, displayScale, pickZoom } from './viewScale';

describe('pickZoom', () => {
  it('넓은 화면은 2배, 좁은 화면은 3배', () => {
    expect(pickZoom(1440)).toBe(2);
    expect(pickZoom(960)).toBe(2);
    expect(pickZoom(959)).toBe(3);
    expect(pickZoom(375)).toBe(3);
  });
});

describe('displayScale', () => {
  it('캔버스 CSS 폭 / 480', () => {
    expect(displayScale(960)).toBe(2);
    expect(displayScale(375)).toBeCloseTo(0.78125);
  });
  it('폭이 0이면 기본 2배', () => {
    expect(displayScale(0)).toBe(2);
  });
});

describe('clampLabel', () => {
  it('스테이지 안쪽이면 그대로', () => {
    expect(clampLabel(200, 150, 80, 30, 375, 250)).toEqual({ x: 200, y: 150 });
  });
  it('왼쪽·오른쪽 가장자리에서 말풍선이 잘리지 않게 민다', () => {
    expect(clampLabel(5, 150, 100, 30, 375, 250).x).toBe(50);
    expect(clampLabel(370, 150, 100, 30, 375, 250).x).toBe(325);
  });
  it('위쪽으로 넘치면 묶음 높이만큼 내린다', () => {
    expect(clampLabel(200, 10, 80, 40, 375, 250).y).toBe(40);
  });
  it('스테이지보다 큰 묶음은 가운데에 둔다', () => {
    expect(clampLabel(10, 10, 500, 30, 375, 250).x).toBe(187.5);
  });
});

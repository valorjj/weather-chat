import { describe, expect, it } from 'vitest';
import { clampLabel, displayScale, pickViewZoom, pickZoom } from './viewScale';

describe('pickZoom', () => {
  it('넓은 화면은 2배, 좁은 화면은 3배', () => {
    expect(pickZoom(1440)).toBe(2);
    expect(pickZoom(960)).toBe(2);
    expect(pickZoom(959)).toBe(3);
    expect(pickZoom(375)).toBe(3);
  });
});

describe('pickViewZoom (ADR-099)', () => {
  it('휴대폰(960 미만)은 그대로 3배', () => {
    expect(pickViewZoom(375, 812)).toBe(3);
    expect(pickViewZoom(959, 600)).toBe(3);
  });
  it('1366x768은 2배, 1920x1080은 3배', () => {
    expect(pickViewZoom(1366, 768)).toBe(2);
    expect(pickViewZoom(1920, 1080)).toBe(3);
  });
  it('현황판이 아래로 가는 960~1279는 2배(가로 공간 부족)', () => {
    expect(pickViewZoom(1100, 1400)).toBe(2);
    expect(pickViewZoom(1279, 1400)).toBe(2);
  });
  it('아주 큰 화면은 4배까지, 낮은 화면도 2배 아래로 안 내려감', () => {
    expect(pickViewZoom(2560, 1440)).toBe(4);
    expect(pickViewZoom(2560, 1080)).toBe(3);
    expect(pickViewZoom(5000, 3000)).toBe(4);
    expect(pickViewZoom(1920, 400)).toBe(2);
  });
  it('높이가 모자라면 높이에 맞춘다', () => {
    expect(pickViewZoom(1920, 900)).toBe(2);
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

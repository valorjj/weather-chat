import { describe, expect, it } from 'vitest';
import { CYCLE_MS, GREEN_MS, RED_MS, YELLOW_MS, currentSignal, signalAdvance, signalAt } from './signal';

describe('signal cycle (ADR-102)', () => {
  it('is 12s green, 3s yellow, 10s red = 25s', () => {
    expect([GREEN_MS, YELLOW_MS, RED_MS, CYCLE_MS]).toEqual([12000, 3000, 10000, 25000]);
    expect(signalAt(0)).toBe('green');
    expect(signalAt(11999)).toBe('green');
    expect(signalAt(12000)).toBe('yellow');
    expect(signalAt(14999)).toBe('yellow');
    expect(signalAt(15000)).toBe('red');
    expect(signalAt(24999)).toBe('red');
    expect(signalAt(25000)).toBe('green');
  });
  it('is deterministic by wall clock and repeats; negative time is safe', () => {
    const t = 1_700_000_000_000;
    expect(signalAt(t)).toBe(signalAt(t + CYCLE_MS * 7));
    expect(signalAt(-1)).toBe('red');
    expect(currentSignal(() => 13000)).toBe('yellow');
  });
});

const CW: [number, number] = [208, 272];

describe('signalAdvance (stop line)', () => {
  it('green never stops', () => {
    expect(signalAdvance(300, -1, -5, 96, 'green', CW)).toBe(295);
    expect(signalAdvance(100, 1, 5, 96, 'green', CW)).toBe(105);
  });
  it('westbound: red stops at the crosswalk right edge', () => {
    expect(signalAdvance(280, -1, -5, 96, 'red', CW)).toBe(275);
    expect(signalAdvance(274, -1, -5, 96, 'red', CW)).toBe(272);
    expect(signalAdvance(272, -1, -5, 96, 'red', CW)).toBe(272);
  });
  it('westbound: yellow stops cars before the line, lets crossed cars go', () => {
    expect(signalAdvance(274, -1, -5, 96, 'yellow', CW)).toBe(272);
    expect(signalAdvance(250, -1, -5, 96, 'yellow', CW)).toBe(245); // 이미 넘음(차 앞이 횡단보도 안)
    expect(signalAdvance(250, -1, -5, 96, 'red', CW)).toBe(245);
  });
  it('eastbound: stops with its front at the crosswalk left edge', () => {
    expect(signalAdvance(100, 1, 5, 96, 'red', CW)).toBe(105);
    expect(signalAdvance(110, 1, 5, 96, 'red', CW)).toBe(112); // 앞 206 → 208 에서 정지(x=112)
    expect(signalAdvance(112, 1, 5, 96, 'red', CW)).toBe(112);
    expect(signalAdvance(130, 1, 5, 96, 'yellow', CW)).toBe(135); // 앞이 이미 정지선을 넘음
  });
  it('without a crosswalk nothing stops', () => {
    expect(signalAdvance(280, -1, -5, 96, 'red', null)).toBe(275);
  });
  it('a queue restarts: after red→green the car moves again', () => {
    expect(signalAdvance(272, -1, -1, 96, 'red', CW)).toBe(272);
    expect(signalAdvance(272, -1, -1, 96, 'green', CW)).toBe(271);
  });
});

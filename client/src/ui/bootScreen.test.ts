import { describe, expect, it } from 'vitest';
import { bootPercent } from './bootScreen';

describe('bootPercent', () => {
  it('maps each stage into its own band, monotonic across stages', () => {
    expect(bootPercent('font', 0)).toBeLessThan(bootPercent('font', 1));
    expect(bootPercent('font', 1)).toBe(bootPercent('assets', 0));
    expect(bootPercent('assets', 1)).toBe(bootPercent('connect', 0));
    expect(bootPercent('connect', 1)).toBe(100);
  });
  it('clamps out-of-range and invalid fractions', () => {
    expect(bootPercent('assets', -1)).toBe(bootPercent('assets', 0));
    expect(bootPercent('assets', 5)).toBe(bootPercent('assets', 1));
    expect(bootPercent('assets', Number.NaN)).toBe(bootPercent('assets', 0));
  });
});

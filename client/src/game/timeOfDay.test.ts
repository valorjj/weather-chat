import { describe, expect, it } from 'vitest';
import { SEOUL_CITY_HALL, TOD, TONES, coordOf, kstDate, parseTod, sunTimesKst, timeOfDayAt, toneAt } from './timeOfDay';

const { lat, lon } = SEOUL_CITY_HALL;
const kst = (y: number, mo: number, d: number, h: number, mi = 0): number => Date.UTC(y, mo - 1, d, h, mi) - 9 * 3600_000;
const minOfDay = (ms: number): number => { const d = new Date(ms + 9 * 3600_000); return d.getUTCHours() * 60 + d.getUTCMinutes(); };

describe('일출·일몰 (서울, KASI 발표값과 몇 분 오차 안)', () => {
  it('동지(2025-12-22): 약 07:43 / 17:17', () => {
    const s = sunTimesKst(2025, 12, 22, lat, lon)!;
    expect(Math.abs(minOfDay(s.sunrise) - (7 * 60 + 43))).toBeLessThanOrEqual(4);
    expect(Math.abs(minOfDay(s.sunset) - (17 * 60 + 17))).toBeLessThanOrEqual(4);
  });
  it('하지(2025-06-21): 약 05:11 / 19:57', () => {
    const s = sunTimesKst(2025, 6, 21, lat, lon)!;
    expect(Math.abs(minOfDay(s.sunrise) - (5 * 60 + 11))).toBeLessThanOrEqual(4);
    expect(Math.abs(minOfDay(s.sunset) - (19 * 60 + 57))).toBeLessThanOrEqual(4);
  });
  it('좌표가 다르면 시각이 다르다(부산은 서울보다 일출이 빠르다)', () => {
    const seoul = sunTimesKst(2025, 12, 22, lat, lon)!;
    const busan = sunTimesKst(2025, 12, 22, 35.18, 129.08)!;
    expect(busan.sunrise).toBeLessThan(seoul.sunrise);
  });
  it('백야 같은 날은 null (대체 시각으로 동작)', () => {
    expect(sunTimesKst(2025, 6, 21, 80, 0)).toBeNull();
    expect(timeOfDayAt(kst(2025, 6, 21, 12), 80, 0)).toBe('day');
  });
  it('KST 날짜 경계', () => {
    expect(kstDate(Date.UTC(2025, 11, 31, 15, 0))).toEqual({ year: 2026, month: 1, day: 1 });
  });
});

describe('시간대 경계(동지 서울)', () => {
  const sun = sunTimesKst(2025, 12, 22, lat, lon)!;
  const at = (ms: number) => timeOfDayAt(ms, lat, lon);
  it('일출 −30분 직전은 밤, 직후는 아침', () => {
    const edge = sun.sunrise + TOD.morningStartMin * 60_000;
    expect(at(edge - 1000)).toBe('night');
    expect(at(edge)).toBe('morning');
  });
  it('일출 +90분 직전은 아침, 직후는 낮', () => {
    const edge = sun.sunrise + TOD.morningEndMin * 60_000;
    expect(at(edge - 1000)).toBe('morning');
    expect(at(edge)).toBe('day');
  });
  it('일몰 −60분 직전은 낮, 직후는 저녁', () => {
    const edge = sun.sunset + TOD.eveningStartMin * 60_000;
    expect(at(edge - 1000)).toBe('day');
    expect(at(edge)).toBe('evening');
  });
  it('일몰 +30분 직전은 저녁, 직후는 밤', () => {
    const edge = sun.sunset + TOD.eveningEndMin * 60_000;
    expect(at(edge - 1000)).toBe('evening');
    expect(at(edge)).toBe('night');
  });
  it('한밤·한낮', () => {
    expect(at(kst(2025, 12, 22, 0, 30))).toBe('night');
    expect(at(kst(2025, 12, 22, 12))).toBe('day');
    expect(at(kst(2025, 12, 22, 23, 59))).toBe('night');
  });
});

describe('톤(서서히 바뀜)', () => {
  const sun = sunTimesKst(2025, 12, 22, lat, lon)!;
  it('경계에서 앞뒤 톤의 가운데쯤이고, 멀어지면 시간대 톤 그대로', () => {
    const edge = sun.sunset + TOD.eveningEndMin * 60_000; // 저녁 → 밤
    const mid = toneAt(edge, lat, lon);
    expect(mid.alpha).toBeGreaterThan(TONES.evening.alpha);
    expect(mid.alpha).toBeLessThan(TONES.night.alpha);
    expect(toneAt(edge + 30 * 60_000, lat, lon).alpha).toBeCloseTo(TONES.night.alpha, 5);
    expect(toneAt(edge - 30 * 60_000, lat, lon).alpha).toBeCloseTo(TONES.evening.alpha, 5);
  });
  it('낮은 투명, 밤 불빛은 최대', () => {
    expect(toneAt(kst(2025, 12, 22, 12), lat, lon)).toMatchObject({ alpha: 0, light: 0 });
    expect(toneAt(kst(2025, 12, 22, 2), lat, lon).light).toBe(1);
  });
  it('시간이 흐르면 밤 쪽으로 단조롭게 어두워진다', () => {
    const start = sun.sunset + (TOD.eveningEndMin - 12) * 60_000;
    let prev = -1;
    for (let i = 0; i <= 24; i++) {
      const a = toneAt(start + i * 60_000, lat, lon).alpha;
      expect(a).toBeGreaterThanOrEqual(prev - 1e-9);
      prev = a;
    }
  });
});

describe('좌표·주소', () => {
  it('좌표 없으면 서울 시청', () => {
    expect(coordOf(null)).toEqual({ lat, lon });
    expect(coordOf([35, 129])).toEqual({ lat: 35, lon: 129 });
    expect(coordOf([NaN, 1])).toEqual({ lat, lon });
  });
  it('?tod= 파싱', () => {
    expect(parseTod('?tod=night')).toBe('night');
    expect(parseTod('?tod=dawn')).toBeNull();
    expect(parseTod('')).toBeNull();
  });
});

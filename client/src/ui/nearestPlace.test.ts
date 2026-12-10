import { describe, expect, it } from 'vitest';
import regionsRaw from '../../../server/app/regions/regions.json?raw';
import type { PlacesTable } from '../net/places';
import { distanceKm, formatKm, nearestPlace } from './nearestPlace';

const raw = JSON.parse(regionsRaw) as PlacesTable;
const table: PlacesTable = { regions: raw.regions, places: raw.places };

describe('nearestPlace (ADR-139)', () => {
  it('하버사인: 서울 시청 ↔ 부산 시청 약 325km', () => {
    expect(distanceKm(37.5663, 126.9779, 35.1796, 129.0756)).toBeGreaterThan(320);
    expect(distanceKm(37.5663, 126.9779, 35.1796, 129.0756)).toBeLessThan(330);
    expect(distanceKm(37.5, 127, 37.5, 127)).toBe(0);
  });
  it('판교 좌표 → 판교테크노밸리(역이 아니라)', () => {
    const r = nearestPlace(37.4021, 127.1086, table)!;
    expect(r.place.id).toBe('office-pangyo');
    expect(r.km).toBeLessThan(1);
  });
  it('서울 시청 → 광화문·종로 근처', () => {
    expect(nearestPlace(37.5663, 126.9779, table)!.place.id).toBe('office-gwanghwamun');
  });
  it('오피스 지구가 가깝지 않은 곳은 구·시 광장(center)', () => {
    expect(nearestPlace(37.6542, 127.0568, table)!.place.id).toBe('gu-nowon');
    expect(nearestPlace(37.3219, 126.8309, table)!.place.id).toBe('city-ansan');
  });
  it('약 40km 밖(부산)이면 null', () => {
    expect(nearestPlace(35.1796, 129.0756, table)).toBeNull();
    expect(nearestPlace(Number.NaN, 127, table)).toBeNull();
  });
  it('지하 승강장 역은 후보에서 뺀다 — 역 바로 위에서도 구·시·오피스 지구가 나온다', () => {
    const stn = raw.places.find((p) => p.id === 'stn-yeoksam')!;
    const only = { regions: raw.regions, places: [stn] };
    expect(nearestPlace(37.5, 127.03, only)).toBeNull();
    for (const p of raw.places.filter((x) => x.kind === 'station').slice(0, 50)) {
      expect(nearestPlace(37.5, 127.03, table)!.place.kind).not.toBe('station');
      expect(p.kind).toBe('station');
    }
  });
  it('formatKm', () => {
    expect(formatKm(1.24)).toBe('1.2km');
    expect(formatKm(0)).toBe('0.0km');
    expect(formatKm(12.6)).toBe('13km');
  });
});

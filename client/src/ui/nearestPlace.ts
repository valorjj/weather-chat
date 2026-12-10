/** 내 위치로 가장 가까운 지상 장소 찾기 (ADR-139). 순수 함수 — 좌표는 이 안에서만 쓰고 어디에도 저장·전송·로그하지 않는다 */
import type { PlaceInfo, PlacesTable } from '../net/places';

/** 이보다 멀면 '가까운 장소가 없어요' */
export const NEAREST_MAX_KM = 40;

/** 하버사인 거리(km) */
export function distanceKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371.0088 * Math.asin(Math.min(1, Math.sqrt(a)));
}

/** 후보: 오피스 지구(자기 좌표)와 구·시(지역 center). 지하 승강장 역은 뺀다 */
export function nearestPlace(lat: number, lon: number, table: PlacesTable, maxKm = NEAREST_MAX_KM): { place: PlaceInfo; km: number } | null {
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  const center = new Map(table.regions.map((r) => [r.code, r.center]));
  let best: { place: PlaceInfo; km: number } | null = null;
  for (const p of table.places) {
    if (p.kind === 'station') continue;
    const c: [number, number] | null | undefined = p.kind === 'office' && p.lat != null && p.lon != null ? [p.lat, p.lon] : p.kind === 'office' ? null : center.get(p.region);
    if (!c) continue;
    const km = distanceKm(lat, lon, c[0], c[1]);
    if (!best || km < best.km) best = { place: p, km };
  }
  return best && best.km <= maxKm ? best : null;
}

/** '1.2km' · 10km 이상은 정수 */
export function formatKm(km: number): string {
  return km < 10 ? `${(Math.round(km * 10) / 10).toFixed(1)}km` : `${Math.round(km)}km`;
}

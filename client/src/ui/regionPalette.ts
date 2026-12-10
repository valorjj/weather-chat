/** 구·시 색: 서울 생활권 5색 + 경기 1색 자체 팔레트 (ADR-087, 구청 CI 색 미사용).
 *  이 파일이 정본이다: 장소 고르기 화면(R8)과 광장 이름판(R7, game/placeSign.ts)이 같은 값을 쓴다. */
export type AreaKey = 'downtown' | 'ne' | 'nw' | 'sw' | 'se' | 'gyeonggi';

export interface AreaStyle { label: string; bg: string; fg: string }

export const AREA_PALETTE: Record<AreaKey, AreaStyle> = {
  downtown: { label: '도심권', bg: '#e8b04a', fg: '#2e1d00' },
  ne: { label: '동북권', bg: '#7fc4e8', fg: '#06263a' },
  nw: { label: '서북권', bg: '#e88fa8', fg: '#3a0b1c' },
  sw: { label: '서남권', bg: '#8fd68a', fg: '#0b2e0a' },
  se: { label: '동남권', bg: '#b79af0', fg: '#1d0c40' },
  gyeonggi: { label: '경기', bg: '#f0a070', fg: '#3a1500' },
};

export function areaKeyOf(region: { group: string; living_area: string | null } | null | undefined): AreaKey {
  if (!region || region.group === 'gyeonggi') return 'gyeonggi';
  const k = region.living_area;
  return k === 'downtown' || k === 'ne' || k === 'nw' || k === 'sw' || k === 'se' ? k : 'downtown';
}

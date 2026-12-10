/** 장소 고르기 순수 함수: 초성 검색·탭 거르기·지금 사람 있는 곳 (docs/10-regions.md §3) */
import { placeTitle, type PlaceInfo, type PlacesSummary, type PlacesTable } from '../net/places';

export type PlaceTab = 'station' | 'seoul' | 'gyeonggi';
export const TAB_LABEL: Record<PlaceTab, string> = { station: '지하철역', seoul: '서울 구', gyeonggi: '경기 시' };
export const TABS: PlaceTab[] = ['station', 'seoul', 'gyeonggi'];
export const LIVE_MAX = 5;

const CHOSEONG = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';

/** '강남' → 'ㄱㄴ'. 한글 음절이 아닌 글자는 그대로 */
export function choseong(s: string): string {
  let out = '';
  for (const ch of s) {
    const c = ch.codePointAt(0)!;
    out += c >= 0xac00 && c <= 0xd7a3 ? CHOSEONG[Math.floor((c - 0xac00) / 588)] : ch;
  }
  return out;
}

/** 'ㄱㄴ'처럼 초성 자음만으로 된 검색어인가 */
export function isChoseongQuery(q: string): boolean {
  return q.length > 0 && Array.from(q).every((ch) => /[ㄱ-ㅎ]/.test(ch));
}

function norm(s: string): string { return s.replace(/\s+/g, '').toLowerCase(); }

/** 이름에 검색어가 들어 있는가(초성이면 초성끼리). 끝의 '역'·'구'·'시'는 붙여 써도 찾는다 */
export function nameMatches(name: string, query: string): boolean {
  const q = norm(query);
  if (!q) return true;
  const n = norm(name);
  if (isChoseongQuery(q)) return choseong(n).includes(q);
  return n.includes(q);
}

function placeNames(p: PlaceInfo): string[] {
  const names = [p.label, placeTitle(p)];
  if (p.kind === 'station') names.push(`${p.label}역`);
  if (p.aliases?.length) names.push(...p.aliases);
  return names;
}

/** 검색: 장소 이름이 맞으면 먼저(앞에서부터 맞는 것 우선), 소속 구·시 이름이 맞으면 그다음. 결과는 최대 max개 */
export function searchPlaces(table: PlacesTable, query: string, max = 30): PlaceInfo[] {
  const q = norm(query);
  if (!q) return [];
  const regionLabel = new Map(table.regions.map((r) => [r.code, r.label]));
  const scored: { p: PlaceInfo; rank: number }[] = [];
  for (const p of table.places) {
    const own = placeNames(p).some((n) => nameMatches(n, q));
    const viaRegion = !own && nameMatches(regionLabel.get(p.region) ?? '', q);
    if (!own && !viaRegion) continue;
    const starts = placeNames(p).some((n) => !isChoseongQuery(q) ? norm(n).startsWith(q) : choseong(norm(n)).startsWith(q));
    scored.push({ p, rank: own ? (starts ? 0 : 1) : 2 });
  }
  scored.sort((a, b) => a.rank - b.rank || (a.p.kind === b.p.kind ? 0 : a.p.kind === 'station' ? 1 : -1) || a.p.label.localeCompare(b.p.label, 'ko'));
  return scored.slice(0, max).map((s) => s.p);
}

/** 탭에 보일 장소(가나다순). 서울 구·경기 시는 광장 하나씩, 역은 역 목록 */
export function placesForTab(table: PlacesTable, tab: PlaceTab): PlaceInfo[] {
  const groupOf = new Map(table.regions.map((r) => [r.code, r.group]));
  const list = table.places.filter((p) => {
    if (tab === 'station') return p.kind === 'station';
    return p.kind !== 'station' && groupOf.get(p.region) === tab;
  });
  return list.slice().sort((a, b) => a.label.localeCompare(b.label, 'ko'));
}

/** '지금 사람 있는 곳': 인원이 1명 이상인 알려진 장소를 인원순(같으면 가나다)으로 max개. 없으면 빈 배열 → 줄 숨김 */
export function livePlaces(table: PlacesTable, summary: PlacesSummary | null | undefined, max = LIVE_MAX): { place: PlaceInfo; count: number }[] {
  if (!summary) return [];
  const out: { place: PlaceInfo; count: number }[] = [];
  for (const s of summary.places) {
    if (!(s.player_count > 0)) continue;
    const place = table.places.find((p) => p.id === s.id);
    if (place) out.push({ place, count: Math.floor(s.player_count) });
  }
  out.sort((a, b) => b.count - a.count || a.place.label.localeCompare(b.place.label, 'ko'));
  return out.slice(0, max);
}

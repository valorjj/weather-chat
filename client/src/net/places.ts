/** 장소·지역 표, 마지막 장소 기억, 지금 있는 장소 상태 (docs/10-regions.md §3, ADR-085) */

export interface RegionInfo { code: string; label: string; group: 'seoul' | 'gyeonggi' | string; living_area: string | null; center?: [number, number] | null }
/** template·variant: 맵 템플릿과 변형 번호(ADR-100). 구버전 서버에는 없다 → station_cross 변형 0 */
export interface PlaceInfo { id: string; kind: 'gu' | 'city' | 'station' | 'office' | string; region: string; label: string; template?: string; variant?: number; sign?: unknown; /** 검색 별칭(역: 괄호 안 이름·옛 이름. 예 DDP·총신대입구) */ aliases?: string[]; /** 오피스 지구만(ADR-138): 대략 위경도와 그룹 */ lat?: number; lon?: number; office_group?: 'core' | 'it' | 'media' | 'gyeonggi' | string }
export interface PlacesTable { regions: RegionInfo[]; places: PlaceInfo[] }
export interface PlacesSummary {
  generated_at: string;
  places: { id: string; player_count: number }[];
  regions: { code: string; dominant_mood: string; player_count: number }[];
}

export const DEFAULT_PLACE_ID = 'gu-gangnam';
export const DEFAULT_REGION_CODE = 'SEOUL_GANGNAM';
export const LAST_PLACE_KEY = 'wc:lastPlace';

/** 서버가 /api/places 를 모르는 구버전이거나 실패했을 때의 표: 강남구 하나 */
export const FALLBACK_TABLE: PlacesTable = {
  regions: [{ code: DEFAULT_REGION_CODE, label: '강남구', group: 'seoul', living_area: 'se' }],
  places: [{ id: DEFAULT_PLACE_ID, kind: 'gu', region: DEFAULT_REGION_CODE, label: '강남구' }],
};

type Store = Pick<Storage, 'getItem' | 'setItem'>;

function localStore(): Store | undefined {
  try { return globalThis.localStorage; } catch { return undefined; }
}

export function loadLastPlace(store: Store | undefined = localStore()): string | null {
  try { return store?.getItem(LAST_PLACE_KEY) || null; } catch { return null; }
}

export function saveLastPlace(id: string, store: Store | undefined = localStore(), session: Store | undefined = sessionStore()): void {
  try { store?.setItem(LAST_PLACE_KEY, id); } catch { /* 무시 */ }
  try { session?.setItem(LAST_PLACE_KEY, id); } catch { /* 무시 */ }
}

function sessionStore(): Store | undefined {
  try { return globalThis.sessionStorage; } catch { return undefined; }
}

/** 이 탭에서 마지막으로 들어간 장소(새로고침 재입장용). 다른 탭이 localStorage 를 덮어써도 이 탭은 자기 장소로 돌아간다 */
export function loadSessionPlace(session: Store | undefined = sessionStore()): string | null {
  try { return session?.getItem(LAST_PLACE_KEY) || null; } catch { return null; }
}

/** `?p=stn-yeoksam` → 'stn-yeoksam'. 없거나 비면 null */
export function placeFromSearch(search: string): string | null {
  try {
    const v = new URLSearchParams(search).get('p');
    return v && v.length <= 64 ? v : null;
  } catch {
    return null;
  }
}

export function findPlace(table: PlacesTable, id: string | null | undefined): PlaceInfo | null {
  if (!id) return null;
  return table.places.find((p) => p.id === id) ?? null;
}

export function regionOf(table: PlacesTable, place: Pick<PlaceInfo, 'region'>): RegionInfo | null {
  return table.regions.find((r) => r.code === place.region) ?? null;
}

/** 화면에 쓰는 장소 이름: 역은 '역삼역', 구·시는 '강남구'·'수원시' (ADR-106) */
export function placeTitle(p: Pick<PlaceInfo, 'kind' | 'label'>): string {
  if (p.kind === 'station') return p.label.endsWith('역') ? p.label : `${p.label}역`;
  return p.label;
}

/** 지금 들어가 있는(들어가려는) 장소. null 이면 아직 모름 → API는 옛 동작(서버 기본 강남) */
let current: { place: PlaceInfo; regionLabel: string } | null = null;
export function setCurrentPlace(place: PlaceInfo, regionLabel: string): void { current = { place, regionLabel }; }
export function getCurrentPlace(): { place: PlaceInfo; regionLabel: string } | null { return current; }
/** 현황판·예보 제목에 쓰는 지역 이름(강남구·수원시…) */
export function currentRegionLabel(): string { return current?.regionLabel ?? '강남구'; }

let tablePromise: Promise<PlacesTable> | null = null;
/** 장소 표를 한 번만 불러온다. 실패하면 강남 하나짜리 표 */
export function loadPlacesTable(fetcher: () => Promise<PlacesTable>): Promise<PlacesTable> {
  tablePromise ??= fetcher().then((t) => (t.places.length ? t : FALLBACK_TABLE)).catch(() => FALLBACK_TABLE);
  return tablePromise;
}

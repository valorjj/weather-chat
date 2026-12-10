import { describe, expect, it } from 'vitest';
import regionsRaw from '../../../server/app/regions/regions.json?raw';
import { FALLBACK_TABLE, findPlace, placeFromSearch, placeTitle, loadLastPlace, saveLastPlace, type PlacesTable } from '../net/places';
import { areaKeyOf } from './regionPalette';
import { choseong, isChoseongQuery, livePlaces, nameMatches, placesForTab, searchPlaces } from './placeSearch';

const T: PlacesTable = {
  regions: [
    { code: 'SEOUL_GANGNAM', label: '강남구', group: 'seoul', living_area: 'se' },
    { code: 'SEOUL_GANGSEO', label: '강서구', group: 'seoul', living_area: 'sw' },
    { code: 'GG_SUWON', label: '수원시', group: 'gyeonggi', living_area: null },
  ],
  places: [
    { id: 'gu-gangnam', kind: 'gu', region: 'SEOUL_GANGNAM', label: '강남구' },
    { id: 'gu-gangseo', kind: 'gu', region: 'SEOUL_GANGSEO', label: '강서구' },
    { id: 'city-suwon', kind: 'city', region: 'GG_SUWON', label: '수원시' },
    { id: 'stn-yeoksam', kind: 'station', region: 'SEOUL_GANGNAM', label: '역삼' },
  ],
};

describe('초성', () => {
  it('choseong', () => { expect(choseong('강남구')).toBe('ㄱㄴㄱ'); expect(choseong('a강')).toBe('aㄱ'); });
  it('isChoseongQuery', () => { expect(isChoseongQuery('ㄱㄴ')).toBe(true); expect(isChoseongQuery('강ㄴ')).toBe(false); expect(isChoseongQuery('')).toBe(false); });
  it('nameMatches', () => {
    expect(nameMatches('강남구', 'ㄱㄴ')).toBe(true);
    expect(nameMatches('강남구', 'ㅅㅇ')).toBe(false);
    expect(nameMatches('강남구', ' 강 남 ')).toBe(true);
  });
});

describe('searchPlaces', () => {
  it('빈 검색어는 결과 없음', () => expect(searchPlaces(T, '  ')).toEqual([]));
  it('초성 ㄱㄴ → 강남구 광장 먼저, 그 구의 역이 뒤', () => expect(searchPlaces(T, 'ㄱㄴ').map((p) => p.id)).toEqual(['gu-gangnam', 'stn-yeoksam']));
  it('역삼역·역삼 모두 역삼역', () => {
    expect(searchPlaces(T, '역삼역')[0].id).toBe('stn-yeoksam');
    expect(searchPlaces(T, '역삼')[0].id).toBe('stn-yeoksam');
    expect(searchPlaces(T, 'ㅇㅅ')[0].id).toBe('stn-yeoksam');
  });
  it('구 이름으로 찾으면 그 구의 역도 나온다(구 광장이 먼저)', () => {
    expect(searchPlaces(T, '강남구').map((p) => p.id)).toEqual(['gu-gangnam', 'stn-yeoksam']);
  });
  it('결과 없음', () => expect(searchPlaces(T, '없는곳')).toEqual([]));
  it('영문은 결과 없음(에러 없이)', () => expect(searchPlaces(T, 'seoul')).toEqual([]));
});

describe('placesForTab', () => {
  it('탭별·가나다순', () => {
    expect(placesForTab(T, 'seoul').map((p) => p.label)).toEqual(['강남구', '강서구']);
    expect(placesForTab(T, 'gyeonggi').map((p) => p.id)).toEqual(['city-suwon']);
    expect(placesForTab(T, 'station').map((p) => p.id)).toEqual(['stn-yeoksam']);
  });
});

describe('livePlaces', () => {
  const sum = (places: { id: string; player_count: number }[]) => ({ generated_at: '', places, regions: [] });
  it('비면 빈 배열', () => { expect(livePlaces(T, sum([]))).toEqual([]); expect(livePlaces(T, null)).toEqual([]); });
  it('인원순·최대 5·모르는 장소와 0명 제외', () => {
    const many = Array.from({ length: 7 }, (_, i) => ({ id: 'gu-gangnam', player_count: i + 1 }));
    expect(livePlaces(T, sum(many))).toHaveLength(5);
    const r = livePlaces(T, sum([{ id: 'city-suwon', player_count: 1 }, { id: 'gu-gangnam', player_count: 3 }, { id: 'zzz', player_count: 9 }, { id: 'gu-gangseo', player_count: 0 }]));
    expect(r.map((x) => [x.place.id, x.count])).toEqual([['gu-gangnam', 3], ['city-suwon', 1]]);
  });
});

describe('places 모듈', () => {
  it('placeTitle', () => {
    expect(placeTitle({ kind: 'station', label: '역삼' })).toBe('역삼역');
    expect(placeTitle({ kind: 'gu', label: '강남구' })).toBe('강남구');
  });
  it('placeFromSearch', () => {
    expect(placeFromSearch('?p=stn-yeoksam')).toBe('stn-yeoksam');
    expect(placeFromSearch('')).toBeNull();
    expect(placeFromSearch('?p=')).toBeNull();
  });
  it('findPlace 모르는 id는 null', () => { expect(findPlace(T, 'x')).toBeNull(); expect(findPlace(FALLBACK_TABLE, 'gu-gangnam')?.label).toBe('강남구'); });
  it('lastPlace는 저장소가 던져도 안전', () => {
    const bad = { getItem() { throw new Error('x'); }, setItem() { throw new Error('x'); } };
    expect(loadLastPlace(bad)).toBeNull();
    expect(() => saveLastPlace('a', bad)).not.toThrow();
    const m = new Map<string, string>();
    const ok = { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
    saveLastPlace('city-suwon', ok);
    expect(loadLastPlace(ok)).toBe('city-suwon');
  });
  it('areaKeyOf', () => {
    expect(areaKeyOf({ group: 'gyeonggi', living_area: null })).toBe('gyeonggi');
    expect(areaKeyOf({ group: 'seoul', living_area: 'sw' })).toBe('sw');
  });
});

describe('역 307곳이 들어간 장소 표 (R18): 별칭 검색·성능', () => {
  const raw = JSON.parse(regionsRaw) as { regions: PlacesTable['regions']; places: PlacesTable['places'] };
  const table: PlacesTable = { regions: raw.regions, places: raw.places };
  it('장소 344곳(구 25 + 시 12 + 역 307), 역 탭은 가나다순 307개', () => {
    expect(table.places).toHaveLength(344);
    expect(placesForTab(table, 'station')).toHaveLength(307);
    expect(placesForTab(table, 'seoul')).toHaveLength(25);
  });
  it('별칭으로 찾는다: DDP·총신대입구·옛 이름', () => {
    expect(searchPlaces(table, 'DDP')[0].id).toBe('stn-dongdaemun-history-culture-park');
    expect(searchPlaces(table, 'ddp')[0].label).toBe('동대문역사문화공원');
    expect(searchPlaces(table, '총신대입구')[0].id).toBe('stn-isu');
    expect(searchPlaces(table, '어린이대공원후문')[0].label).toBe('아차산');
    expect(searchPlaces(table, 'ㄷㄷㅁㅇㅅㅁㅎㄱㅇ')[0].label).toBe('동대문역사문화공원');
  });
  it('역삼은 정확히 한 곳이고 최대 30개만 돌려주며, 백 번 검색해도 빠르다', () => {
    expect(searchPlaces(table, '역삼')[0].id).toBe('stn-yeoksam');
    expect(searchPlaces(table, '역').length).toBeLessThanOrEqual(30);
    const t0 = performance.now();
    for (let i = 0; i < 100; i++) searchPlaces(table, i % 2 ? 'ㅅㅇ' : '서울');
    expect(performance.now() - t0).toBeLessThan(500);
  });
});

import { describe, expect, it } from 'vitest';
import type { PlacesSummary, PlacesTable } from '../net/places';
import { aloneNudge, togetherText, topTogether } from './togetherModel';

const table: PlacesTable = {
  regions: [{ code: 'R', label: '서울', group: 'seoul', living_area: 'se' }],
  places: [
    { id: 'gu-a', kind: 'gu', region: 'R', label: '가구' },
    { id: 'gu-b', kind: 'gu', region: 'R', label: '나구' },
    { id: 'stn-c', kind: 'station', region: 'R', label: '동대문역사문화공원' },
  ],
};
const sum = (...c: [string, number][]): PlacesSummary => ({ generated_at: '', places: c.map(([id, player_count]) => ({ id, player_count })), regions: [] });
const base = { table, myPlaceId: 'gu-a', playersInRoom: 1, isPlayer: true, dismissed: new Set<string>() };

describe('topTogether', () => {
  it('사람이 가장 많은 곳', () => expect(topTogether(table, sum(['gu-a', 2], ['gu-b', 5]))?.place.id).toBe('gu-b'));
  it('동률이면 가나다순', () => expect(topTogether(table, sum(['gu-b', 3], ['gu-a', 3]))?.place.id).toBe('gu-a'));
  it('0명·알 수 없는 곳·응답 없음은 null', () => {
    expect(topTogether(table, sum(['gu-a', 0], ['nope', 9]))).toBeNull();
    expect(topTogether(table, null)).toBeNull();
  });
  it('내 장소는 뺀다', () => expect(topTogether(table, sum(['gu-a', 9], ['gu-b', 1]), 'gu-a')?.place.id).toBe('gu-b'));
});

describe('aloneNudge', () => {
  it('혼자이고 다른 곳에 사람이 있으면 그곳', () => expect(aloneNudge({ ...base, summary: sum(['gu-a', 1], ['gu-b', 2]) })?.place.id).toBe('gu-b'));
  it('내 방만 있으면 null', () => expect(aloneNudge({ ...base, summary: sum(['gu-a', 1]) })).toBeNull());
  it('다른 곳이 0명이면 null', () => expect(aloneNudge({ ...base, summary: sum(['gu-a', 1], ['gu-b', 0]) })).toBeNull());
  it('내 방에 둘 이상이면 null', () => expect(aloneNudge({ ...base, playersInRoom: 2, summary: sum(['gu-b', 4]) })).toBeNull());
  it('관람자·응답 없음은 null', () => {
    expect(aloneNudge({ ...base, isPlayer: false, summary: sum(['gu-b', 4]) })).toBeNull();
    expect(aloneNudge({ ...base, summary: null })).toBeNull();
  });
  it('닫은 장소는 다시 띄우지 않고, 다른 장소로 바꿔 띄우지도 않는다', () => {
    const s = sum(['gu-b', 4], ['stn-c', 2]);
    expect(aloneNudge({ ...base, summary: s, dismissed: new Set(['gu-b']) })).toBeNull();
  });
  it('1위가 바뀌면(닫지 않은 장소) 띄운다', () => {
    expect(aloneNudge({ ...base, summary: sum(['gu-b', 1], ['stn-c', 3]), dismissed: new Set(['gu-b']) })?.place.id).toBe('stn-c');
  });
});

describe('togetherText', () => {
  it('장소 이름과 인원', () => expect(togetherText({ place: table.places[2], count: 99 })).toBe('지금 동대문역사문화공원역에 99명 있어요'));
});

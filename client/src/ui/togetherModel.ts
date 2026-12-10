/** '같이 가기'(입장 화면 큰 버튼)·'혼자일 때 안내 띠' 판정 순수 함수 (ADR-131 1단계) */
import { placeTitle, type PlaceInfo, type PlacesSummary, type PlacesTable } from '../net/places';
import { livePlaces } from './placeSearch';

export interface Together { place: PlaceInfo; count: number }

/** 사람이 가장 많은 장소 1곳(동률이면 livePlaces 정렬: 가나다). excludeId(지금 있는 곳)는 뺀다. 아무도 없으면 null */
export function topTogether(table: PlacesTable, summary: PlacesSummary | null | undefined, excludeId?: string | null): Together | null {
  const live = livePlaces(table, summary, Infinity).filter((t) => t.place.id !== excludeId);
  return live[0] ?? null;
}

/**
 * 혼자일 때 안내 띠: 내 방 인원이 나 1명(playersInRoom===1, 플레이어일 때)이고 다른 장소에 사람이 있을 때만.
 * 1위 장소를 이미 닫았다면(dismissed) 다른 장소로 바꿔 다시 띄우지 않고 null(귀찮게 하지 않는다)
 */
export function aloneNudge(opts: {
  table: PlacesTable;
  summary: PlacesSummary | null | undefined;
  myPlaceId: string | null;
  playersInRoom: number;
  isPlayer: boolean;
  dismissed: ReadonlySet<string>;
}): Together | null {
  if (!opts.isPlayer || opts.playersInRoom !== 1) return null;
  const top = topTogether(opts.table, opts.summary, opts.myPlaceId);
  return top && !opts.dismissed.has(top.place.id) ? top : null;
}

/** 띠·버튼 글자: 장소 이름은 placeTitle(예 '동대문역사문화공원역'), 인원은 정수 */
export function togetherText(t: Together): string { return `지금 ${placeTitle(t.place)}에 ${t.count}명 있어요`; }

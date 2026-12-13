/** 수집첩·선물 상자의 상태 규칙 (ADR-167). DOM 없음 — vitest로 시험한다. */
import type { CollectionResponse, RewardInfo, TrinketInfo } from '../protocol';

export const SILHOUETTE_NAME = '???';
export const DONE_FALLBACK = '오늘 선물은 다 받았어요, 내일 또 만나요';

export interface Cell {
  key: string;
  owned: boolean;
  /** 못 받은 칸은 '???' (실루엣 칸) */
  name: string;
  group: TrinketInfo['group'];
  carried: boolean;
  count: number;
}

/** 서버 카탈로그 순서 그대로 칸을 만든다. 못 받은 칸은 이름을 숨긴다 */
export function buildCells(data: CollectionResponse, carried: string | null): Cell[] {
  return data.catalog.map((t) => {
    const own = data.owned[t.key];
    return { key: t.key, owned: own !== undefined, name: own ? t.name : SILHOUETTE_NAME, group: t.group, carried: own !== undefined && carried === t.key, count: own?.count ?? 0 };
  });
}

/** 한 쪽에 보이는 칸 수. 소품 수가 늘면 쪽 수만 늘어난다(카탈로그는 서버 표) */
export const PAGE_SIZE = 24;
export const pageCount = (total: number): number => Math.max(1, Math.ceil(total / PAGE_SIZE));
export const pageSlice = <T>(items: readonly T[], page: number): T[] => items.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

/** 전체 기준 '7/72' */
export function countLabel(data: Pick<CollectionResponse, 'owned_count' | 'total'>): string {
  return `${data.owned_count}/${data.total}`;
}

export interface CellDetail { title: string; desc: string; action: 'carry' | 'drop' | null; actionLabel: string }

/** 칸을 눌렀을 때 아래 설명 줄: 받은 칸은 이름·한 줄 설명과 들고 다니기/내려놓기, 못 받은 칸은 힌트만 */
export function cellDetail(cell: Cell | null, info: TrinketInfo | undefined, canCarry: boolean): CellDetail {
  if (!cell || !cell.owned || !info) {
    return { title: SILHOUETTE_NAME, desc: cell ? '아직 못 받은 소품이에요. 제보하면 만날 수 있어요.' : '칸을 눌러 보세요.', action: null, actionLabel: '' };
  }
  if (!canCarry) return { title: info.name, desc: info.desc, action: null, actionLabel: '' };
  return cell.carried
    ? { title: info.name, desc: info.desc, action: 'drop', actionLabel: '내려놓기' }
    : { title: info.name, desc: info.desc, action: 'carry', actionLabel: '들고 다니기' };
}

/** 들고 다니기 토글: 이미 든 것을 다시 고르면 내려놓는다 */
export function nextCarried(current: string | null, picked: string): string | null {
  return current === picked ? null : picked;
}

// ---- 선물 상자 ----
export type GiftPhase = 'closed' | 'opening' | 'open';
export type GiftEvent = 'press' | 'done';

/** 닫힘 → (누름) 펑 여는 중 → (끝) 열림. 이미 열리는 중·열린 뒤의 누름은 무시 */
export function giftNext(phase: GiftPhase, ev: GiftEvent): GiftPhase {
  if (phase === 'closed' && ev === 'press') return 'opening';
  if (phase === 'opening' && ev === 'done') return 'open';
  return phase;
}

export const GIFT_POP_MS = 450;

export interface GiftText { headline: string; sub: string; badge: string | null; today: string }

export function giftText(r: RewardInfo): GiftText {
  const today = `오늘 ${Math.min(r.granted_today, r.daily_limit)}/${r.daily_limit}번째 선물`;
  if (r.status === 'daily_done') return { headline: r.message || DONE_FALLBACK, sub: '', badge: null, today: `오늘 ${r.daily_limit}/${r.daily_limit}` };
  return { headline: r.trinket.name, sub: r.trinket.desc, badge: r.is_new ? 'NEW!' : null, today };
}

// ---- 내 코드 ----
export const MASKED_CODE = '••••-••••-••••-••••';

/** 처음엔 가려 두고 '보기'를 눌러야 보인다. 코드가 아직 없으면(첫 선물 전) 안내 문구 */
export function codeDisplay(code: string | null, shown: boolean): string {
  if (!code) return '첫 선물을 받으면 생겨요';
  return shown ? code : MASKED_CODE;
}

export const NEW_CODE_WARN = '옛 코드는 바로 쓸 수 없게 돼요. 한 번 더 누르면 새로 받아요.';

/** 입력칸 정리: 공백·소문자 정리(서버가 O/0 등을 바로잡는다). 너무 길면 자른다 */
export function cleanCodeInput(raw: string): string {
  return raw.trim().toUpperCase().replace(/\s+/g, '-').slice(0, 40);
}

export function transferErrorText(status: number, retryAfter: number | null): string {
  if (status === 404) return '코드가 맞지 않거나 시간이 지났어요. 옮기는 쪽에서 새 코드를 만들어 주세요.';
  if (status === 429) return `시도가 너무 많아요. ${retryAfter ? `${Math.ceil(retryAfter / 60)}분 뒤` : '잠시 뒤'}에 다시 해 주세요.`;
  if (status === 409) return '이 브라우저는 이미 다른 수집첩이 있어요. 새로고침 뒤 다시 시도해 주세요.';
  if (status === 422) return '코드 모양이 맞지 않아요. 예: KIWI-7Q3M-K9XD-FROST';
  return '서버에 연결할 수 없어요. 잠시 뒤 다시 해 주세요.';
}

export function newCodeErrorText(status: number): string {
  if (status === 429) return '새 코드를 너무 자주 받았어요. 잠시 뒤 다시 해 주세요.';
  return '새 코드를 받을 수 없어요. 잠시 뒤 다시 해 주세요.';
}

import type { BoardSnapshot, ForecastGap } from '../protocol';

/**
 * 체감 차이(ADR-131 3단계) 순수 판정: 서버가 준 dominant_gap·gap_counts를 화면 쪽 종류로 옮긴다.
 * 뚜렷함 판정(표본 2건·50%)은 서버 몫이고, 여기서는 모르는 값·구버전 서버(필드 없음)를 안전하게 '없음'으로 둔다.
 */
export type GapKind = 'cold' | 'warm' | 'wet' | 'match' | 'none';

export interface GapView {
  kind: GapKind;
  /** 더 추움에서 '훨씬'(MUCH_COLDER)이 다수일 때 */
  strong: boolean;
  /** 다수 의견 쪽 인원(더 추움은 두 값 합) */
  count: number;
  /** 최근 60분 의견 전체 */
  total: number;
}

type GapBoard = Pick<BoardSnapshot, 'dominant_gap' | 'gap_counts'>;

const KIND_OF: Record<ForecastGap, Exclude<GapKind, 'none'>> = {
  MUCH_COLDER_THAN_FORECAST: 'cold',
  COLDER_THAN_FORECAST: 'cold',
  MATCHES_FORECAST: 'match',
  WARMER_OR_HUMIDER_THAN_FORECAST: 'warm',
  UNEXPECTED_PRECIPITATION_OR_WIND: 'wet',
};

const num = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? Math.floor(v) : 0);

export function gapView(board: GapBoard | null | undefined): GapView {
  const counts = board?.gap_counts ?? {};
  const total = (Object.keys(KIND_OF) as ForecastGap[]).reduce((a, g) => a + num(counts[g]), 0);
  const dom = board?.dominant_gap;
  const kind = dom && dom !== 'UNCLEAR' ? KIND_OF[dom] : undefined;
  if (!kind) return { kind: 'none', strong: false, count: 0, total };
  const count = (Object.keys(KIND_OF) as ForecastGap[]).filter((g) => KIND_OF[g] === kind).reduce((a, g) => a + num(counts[g]), 0);
  return { kind, strong: dom === 'MUCH_COLDER_THAN_FORECAST', count: Math.min(count, total), total };
}

/** 광장 연출 계획. breath 0=없음 1=보통 2='훨씬' */
export interface GapFxPlan { breath: 0 | 1 | 2; shrink: boolean; sweat: boolean; streaks: boolean }
export const NO_GAP_FX: GapFxPlan = { breath: 0, shrink: false, sweat: false, streaks: false };

/** 다수 의견이 뚜렷할 때만 켠다. 지하 승강장(실내, ADR-120)은 비·바람만 끄고 추움·더움은 한다 */
export function gapFxPlan(view: GapView, indoor: boolean): GapFxPlan {
  switch (view.kind) {
    case 'cold': return { ...NO_GAP_FX, breath: view.strong ? 2 : 1, shrink: true };
    case 'warm': return { ...NO_GAP_FX, sweat: true };
    case 'wet': return indoor ? NO_GAP_FX : { ...NO_GAP_FX, streaks: true };
    default: return NO_GAP_FX;
  }
}

/** DEV 전용(?gapdemo=cold-4-5 · mcold-5-5 · warm-3-4 · wet-20-20 · same-3-4 · few · split · none): 상태를 강제로 만든다 */
export function gapDemoFromQuery(search: string): GapBoard | null {
  const raw = new URLSearchParams(search).get('gapdemo');
  if (!raw) return null;
  const [name, a, b] = raw.split('-');
  const total = Math.max(1, Number(b) || 5);
  const n = Math.min(total, Math.max(1, Number(a) || total));
  const rest = total - n;
  const mk = (g: ForecastGap, other: ForecastGap = 'MATCHES_FORECAST'): GapBoard => ({
    dominant_gap: g,
    gap_counts: rest ? { [g]: n, [other]: rest } : { [g]: n },
  });
  switch (name) {
    case 'cold': return mk('COLDER_THAN_FORECAST');
    case 'mcold': return mk('MUCH_COLDER_THAN_FORECAST');
    case 'warm': return mk('WARMER_OR_HUMIDER_THAN_FORECAST');
    case 'wet': return mk('UNEXPECTED_PRECIPITATION_OR_WIND');
    case 'same': return mk('MATCHES_FORECAST', 'COLDER_THAN_FORECAST');
    case 'few': return { dominant_gap: 'UNCLEAR', gap_counts: { COLDER_THAN_FORECAST: 1 } };
    case 'split': return { dominant_gap: 'UNCLEAR', gap_counts: { COLDER_THAN_FORECAST: 2, WARMER_OR_HUMIDER_THAN_FORECAST: 2 } };
    case 'none': return { dominant_gap: 'UNCLEAR', gap_counts: {} };
    default: return null;
  }
}

/** 정보 패널 카드 문구 모델 */
export type GapCardState = 'empty' | 'few' | 'split' | 'clear';
export interface GapCardModel {
  state: GapCardState;
  kma: string;
  /** clear: '사람들: …', 그 밖에는 안내 문구 */
  people: string;
  /** clear일 때만: '(5명 중 4명)' */
  count: string;
  /** 0~1, clear일 때만 막대용 */
  share: number;
  kind: GapKind;
}

export const GAP_EMPTY_TEXT = '아직 제보가 없어요 — 지금 날씨를 알려 주세요';

const LABEL: Record<Exclude<GapKind, 'none'>, string> = {
  cold: '예보보다 추워요',
  warm: '예보보다 덥고 습해요',
  wet: '예상 못한 비·바람이 있어요',
  match: '예보와 비슷해요',
};

export function gapCardModel(board: GapBoard | null | undefined, feel: number | null): GapCardModel {
  const v = gapView(board);
  const kma = `기상청 체감 ${feel === null ? '-' : `${Math.round(feel)}°`}`;
  const base = { kma, count: '', share: 0, kind: v.kind };
  if (v.kind !== 'none') {
    const label = v.kind === 'cold' && v.strong ? '예보보다 훨씬 추워요' : LABEL[v.kind];
    return { ...base, state: 'clear', people: `사람들: ${label}`, count: `(${v.total}명 중 ${v.count}명)`, share: v.total ? v.count / v.total : 0 };
  }
  if (v.total === 0) return { ...base, state: 'empty', people: GAP_EMPTY_TEXT };
  if (v.total < 2) return { ...base, state: 'few', people: '제보가 1명뿐이에요 — 더 모이면 비교해 드려요' };
  return { ...base, state: 'split', people: `의견이 갈려요 (${v.total}명 제보)` };
}

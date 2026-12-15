/** 제보 '접수 완료 · 정리 중' 창의 문구와 도트 애니메이션 규칙 (ADR-174-3). DOM 은 reportModal.ts */
import type { JobOutcome } from '../net/reportJob';
import type { PostReportResponse } from '../protocol';
import { MOOD_LABEL } from './labels';

export const PENDING_TITLE = '접수 완료 · 정리 중';
export const PENDING_HINT = '창을 닫아도 결과는 알려 드려요.';
export const SLOW_NOTICE = '정리가 조금 늦어지고 있어요. 창을 닫고 기다리셔도 결과를 알려 드려요.';
export const FAILED_TEXT = '정리하지 못했어요. 5분 뒤에 다시 제보해 주세요.';
export const LOST_TEXT = '결과를 받지 못했어요. 제보는 접수됐을 수 있어요. 잠시 뒤 현황판을 확인해 주세요.';
export const DOT_COUNT = 5;
const POSITION_MAX = 99;

/** 대기 순번 문구. 1 이하(곧 처리)·잘못된 값도 안전하게 */
export function positionText(position: number): string {
  const n = Number.isFinite(position) ? Math.max(1, Math.floor(position)) : 1;
  return `대기 순번 ${n > POSITION_MAX ? `${POSITION_MAX}+` : n}번`;
}

/** 창을 닫은 뒤 결과가 왔을 때 알림(토스트) 문구 */
export function lateResultText(res: PostReportResponse): string {
  if (res.is_fallback) return '정리 도우미가 쉬고 있어서 제보가 현황판에는 반영되지 않았어요.';
  const mood = MOOD_LABEL[res.result.weather_mood];
  const gift = res.reward && res.reward.status === 'granted' ? ` · 선물 ${res.reward.trinket.name}` : '';
  return `제보가 접수됐어요${mood ? ` · ${mood}` : ''}${gift}`;
}

export type OutcomeUi =
  | { kind: 'result'; res: PostReportResponse } // 창이 열려 있음: 같은 창에서 결과 카드·선물 상자
  | { kind: 'failure'; text: string } // 창이 열려 있음: 실패 안내 카드
  | { kind: 'toast'; text: string }; // 창을 닫음: 알림

/** 비동기 결과가 왔을 때 화면을 어떻게 바꿀지(창이 열려 있는지에 따라) */
export function outcomeUi(o: JobOutcome, windowClosed: boolean): OutcomeUi {
  if (o.status === 'done') return windowClosed ? { kind: 'toast', text: lateResultText(o.res) } : { kind: 'result', res: o.res };
  const text = o.status === 'failed' ? FAILED_TEXT : LOST_TEXT;
  return windowClosed ? { kind: 'toast', text } : { kind: 'failure', text };
}

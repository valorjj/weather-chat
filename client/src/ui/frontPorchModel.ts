import type { BoardResponse } from '../protocol';
import { MOOD_LABEL } from './labels';

/** 현관 한 줄 소개. 지역 이름(강남구·수원시…)의 끝 '구'·'시'를 뗀 짧은 이름을 쓴다 */
export function porchIntro(regionLabel = '강남구'): string {
  const short = regionLabel.length > 2 ? regionLabel.replace(/[구시]$/, '') : regionLabel;
  return `${short}에서 지금 느끼는 날씨를 익명으로 한마디`;
}

/** 이전 이름(강남 기본값) */
export const PORCH_INTRO = porchIntro();

/** 입장 모달 '현관'의 현황 한 줄(ADR-070). 인원·분위기 둘 다 알 수 없으면 null → 줄을 숨긴다. */
export function porchStatus(board: Pick<BoardResponse, 'player_count' | 'dominant_mood'> | null | undefined): string | null {
  if (!board) return null;
  const parts: string[] = [];
  const n = board.player_count;
  if (typeof n === 'number' && Number.isFinite(n) && n >= 0) parts.push(n === 0 ? '지금 광장이 비어 있어요' : `지금 ${Math.floor(n)}명`);
  const mood = board.dominant_mood;
  if (mood && mood !== 'UNCLEAR' && mood in MOOD_LABEL) parts.push(`분위기: ${MOOD_LABEL[mood]}`);
  return parts.length ? parts.join(' · ') : null;
}

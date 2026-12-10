import type { KmaSnapshot } from '../protocol';
import { forecastIconKey, hourOf, isNightHour, monthOf, type ForecastIconKey } from './forecastModel';

/** 현황판 RPG 창 스타일(ADR-055)의 순수 로직: 섹션 정의, 키워드 ■ 막대, 기상청 도트 아이콘 선택 */

export type SectionKey = 'kma' | 'gap' | 'diary' | 'mood' | 'keys' | 'props' | 'reports';

/** 섹션별 고정 색 리본. 글자색은 리본 배경과 WCAG AA(4.5:1) 이상 대비가 되도록 고른다 */
export const SECTION_STYLE: Record<SectionKey, { title: string; bg: string; fg: string }> = {
  kma: { title: '기상청 실황', bg: '#2a6fc9', fg: '#ffffff' }, // 파랑
  gap: { title: '체감 차이', bg: '#b8335a', fg: '#ffffff' }, // 자홍
  diary: { title: '오늘의 체감 기록', bg: '#a64b17', fg: '#ffffff' }, // 갈색 주황
  mood: { title: '지금 분위기', bg: '#2a7d46', fg: '#ffffff' }, // 초록
  keys: { title: '많이 나온 말', bg: '#f0a030', fg: '#1b1b24' }, // 주황
  props: { title: '챙기면 좋은 것', bg: '#177a7a', fg: '#ffffff' }, // 청록
  reports: { title: '최근 제보', bg: '#7a4fc4', fg: '#ffffff' }, // 보라
};

export const KEYWORD_BAR_CELLS = 8;

/** '챙기면 좋은 것' 칸 모델(ADR-071): 켜진 소품은 선명한 배지, 나머지는 흐린 작은 아이콘, 하나도 없으면 안내 한 줄 */
export interface PropsPanelModel<T extends string> { active: T[]; inactive: T[]; hint: string | null }
export const PROPS_EMPTY_HINT = '두 명 이상이 말하면 켜져요';
export function propsPanelModel<T extends string>(order: readonly T[], activeList: readonly string[]): PropsPanelModel<T> {
  const active = order.filter((p) => activeList.includes(p));
  const inactive = order.filter((p) => !activeList.includes(p));
  return { active, inactive, hint: active.length === 0 ? PROPS_EMPTY_HINT : null };
}

/** 가장 많은 키워드가 가득(8칸) 차고, 나머지는 비율대로 올림(최소 1칸) */
export function keywordBar(count: number, max: number, cells = KEYWORD_BAR_CELLS): number {
  if (count <= 0 || max <= 0) return 0;
  return Math.max(1, Math.min(cells, Math.ceil((count / max) * cells)));
}

/** 현황판 기상청 카드의 도트 아이콘: 관측 시각으로 낮/밤을 가려 예보 창과 같은 아이콘 세트를 쓴다 */
export function kmaIconKey(k: Pick<KmaSnapshot, 'precip' | 'sky' | 'observed_at'>): ForecastIconKey {
  const hr = hourOf(k.observed_at) ?? 12;
  return forecastIconKey(k.precip, k.sky, isNightHour(hr, monthOf(k.observed_at)));
}

/** 상대 luminance 기반 대비비(테스트용). #rrggbb */
export function contrastRatio(a: string, b: string): number {
  const lum = (hex: string): number => {
    const v = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
      .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  };
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

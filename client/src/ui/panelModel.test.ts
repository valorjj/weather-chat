import { describe, expect, it } from 'vitest';
import { contrastRatio, keywordBar, kmaIconKey, propsPanelModel, PROPS_EMPTY_HINT, SECTION_STYLE } from './panelModel';

describe('챙기면 좋은 것 칸 모델', () => {
  const order = ['A', 'B', 'C'] as const;
  it('비었으면 전부 흐린 목록 + 안내 한 줄', () => {
    expect(propsPanelModel(order, [])).toEqual({ active: [], inactive: ['A', 'B', 'C'], hint: PROPS_EMPTY_HINT });
    expect(PROPS_EMPTY_HINT).toBe('두 명 이상이 말하면 켜져요');
  });
  it('켜진 소품은 순서 고정으로 선명하게, 나머지는 흐리게, 안내는 없다', () => {
    expect(propsPanelModel(order, ['C', 'A'])).toEqual({ active: ['A', 'C'], inactive: ['B'], hint: null });
  });
  it('알 수 없는 값은 무시한다', () => {
    expect(propsPanelModel(order, ['X']).active).toEqual([]);
  });
  it('섹션 제목', () => { expect(SECTION_STYLE.props.title).toBe('챙기면 좋은 것'); });
});

describe('키워드 ■ 막대', () => {
  it('최다 키워드가 가득, 나머지는 비율 올림·최소 1칸', () => {
    expect(keywordBar(5, 5)).toBe(8);
    expect(keywordBar(3, 6)).toBe(4);
    expect(keywordBar(1, 20)).toBe(1);
    expect(keywordBar(2, 3)).toBe(6);
  });
  it('0·비정상 입력은 0칸, 칸 수는 넘지 않는다', () => {
    expect(keywordBar(0, 5)).toBe(0);
    expect(keywordBar(3, 0)).toBe(0);
    expect(keywordBar(9, 3)).toBe(8);
    expect(keywordBar(2, 4, 4)).toBe(2);
  });
});

describe('기상청 카드 아이콘', () => {
  const k = (over = {}) => ({ precip: 'NONE' as const, sky: 'CLEAR' as const, observed_at: '2026-12-09T14:00:00+09:00', ...over });
  it('낮 맑음=해, 밤 맑음=달, 강수 우선, 정보 없음=?', () => {
    expect(kmaIconKey(k())).toBe('sun');
    expect(kmaIconKey(k({ observed_at: '2026-12-09T21:00:00+09:00' }))).toBe('moon');
    expect(kmaIconKey(k({ precip: 'RAIN' }))).toBe('rain');
    expect(kmaIconKey(k({ sky: null }))).toBe('unknown');
  });
});

describe('섹션 리본 색 대비(WCAG AA)', () => {
  it.each(Object.entries(SECTION_STYLE))('%s 리본 글자 4.5:1 이상', (_k, s) => {
    expect(contrastRatio(s.fg, s.bg)).toBeGreaterThanOrEqual(4.5);
  });
  it('리본 색은 서로 다르다', () => {
    expect(new Set(Object.values(SECTION_STYLE).map((s) => s.bg)).size).toBe(6);
  });
});

describe('본문·강조 글자색 대비(어두운 상자 배경 위, WCAG AA)', () => {
  const bg = '#151922'; // --fc-bg
  const slot = '#0f131b'; // --fc-slot
  it.each([
    ['muted', '#8b95aa', bg], ['amber(기온)', '#ffcf5a', bg], ['mood 초록', '#86e6a2', bg],
    ['accent(비교 줄)', '#6cb6ff', bg], ['text', '#e8edf7', slot], ['슬롯 횟수', '#ffb347', slot],
    ['제보 분위기', '#d9c2ff', slot], ['muted/슬롯', '#8b95aa', slot], ['순위 칸 글자', '#1b1b24', '#f0a030'],
  ])('%s', (_n, fg, back) => {
    expect(contrastRatio(fg, back)).toBeGreaterThanOrEqual(4.5);
  });
});

import { describe, expect, it } from 'vitest';
import { GAP_EMPTY_TEXT, NO_GAP_FX, gapCardModel, gapDemoFromQuery, gapFxPlan, gapView } from './gapView';

describe('gapView', () => {
  it('구버전 서버(필드 없음)·null은 없음', () => {
    expect(gapView(undefined).kind).toBe('none');
    expect(gapView({}).kind).toBe('none');
    expect(gapView(null).total).toBe(0);
  });
  it('UNCLEAR·모르는 값은 없음이고 total은 센다', () => {
    expect(gapView({ dominant_gap: 'UNCLEAR', gap_counts: { COLDER_THAN_FORECAST: 1 } })).toMatchObject({ kind: 'none', total: 1 });
    expect(gapView({ dominant_gap: 'BOGUS' as never, gap_counts: {} }).kind).toBe('none');
  });
  it('더 추움은 두 값을 합치고 MUCH면 강도', () => {
    const c = { COLDER_THAN_FORECAST: 2, MUCH_COLDER_THAN_FORECAST: 2, MATCHES_FORECAST: 1 };
    expect(gapView({ dominant_gap: 'MUCH_COLDER_THAN_FORECAST', gap_counts: c })).toEqual({ kind: 'cold', strong: true, count: 4, total: 5 });
    expect(gapView({ dominant_gap: 'COLDER_THAN_FORECAST', gap_counts: c }).strong).toBe(false);
  });
  it('음수·NaN 개수는 0으로', () => {
    expect(gapView({ dominant_gap: 'MATCHES_FORECAST', gap_counts: { MATCHES_FORECAST: 2, COLDER_THAN_FORECAST: -3, WARMER_OR_HUMIDER_THAN_FORECAST: NaN } })).toMatchObject({ count: 2, total: 2 });
  });
});

describe('gapFxPlan', () => {
  const v = (kind: 'cold' | 'warm' | 'wet' | 'match' | 'none', strong = false) => ({ kind, strong, count: 3, total: 4 });
  it('뚜렷하지 않으면 끈다', () => {
    expect(gapFxPlan(v('none'), false)).toEqual(NO_GAP_FX);
    expect(gapFxPlan(v('match'), false)).toEqual(NO_GAP_FX);
  });
  it('추움: 입김 + 움츠림, 훨씬이면 입김 2단계', () => {
    expect(gapFxPlan(v('cold'), false)).toMatchObject({ breath: 1, shrink: true });
    expect(gapFxPlan(v('cold', true), false).breath).toBe(2);
  });
  it('더움: 땀', () => { expect(gapFxPlan(v('warm'), false).sweat).toBe(true); });
  it('비바람: 실내(승강장)에서는 끈다, 추움·더움은 실내에서도 한다', () => {
    expect(gapFxPlan(v('wet'), false).streaks).toBe(true);
    expect(gapFxPlan(v('wet'), true)).toEqual(NO_GAP_FX);
    expect(gapFxPlan(v('cold'), true).shrink).toBe(true);
    expect(gapFxPlan(v('warm'), true).sweat).toBe(true);
  });
});

describe('gapCardModel', () => {
  it('제보 없음: 권유 문구', () => {
    expect(gapCardModel({ dominant_gap: 'UNCLEAR', gap_counts: {} }, -1)).toMatchObject({ state: 'empty', people: GAP_EMPTY_TEXT, kma: '기상청 체감 -1°' });
    expect(gapCardModel(undefined, null).kma).toBe('기상청 체감 -');
  });
  it('표본 부족·의견 갈림', () => {
    expect(gapCardModel({ dominant_gap: 'UNCLEAR', gap_counts: { COLDER_THAN_FORECAST: 1 } }, 3).state).toBe('few');
    expect(gapCardModel({ dominant_gap: 'UNCLEAR', gap_counts: { COLDER_THAN_FORECAST: 2, MATCHES_FORECAST: 2 } }, 3)).toMatchObject({ state: 'split', people: '의견이 갈려요 (4명 제보)' });
  });
  it('뚜렷함: 문구·인원·비율', () => {
    const m = gapCardModel({ dominant_gap: 'COLDER_THAN_FORECAST', gap_counts: { COLDER_THAN_FORECAST: 4, MATCHES_FORECAST: 1 } }, -0.6);
    expect(m).toMatchObject({ state: 'clear', people: '사람들: 예보보다 추워요', count: '(5명 중 4명)', kma: '기상청 체감 -1°' });
    expect(m.share).toBeCloseTo(0.8);
    expect(gapCardModel({ dominant_gap: 'MUCH_COLDER_THAN_FORECAST', gap_counts: { MUCH_COLDER_THAN_FORECAST: 3 } }, 0).people).toBe('사람들: 예보보다 훨씬 추워요');
    expect(gapCardModel({ dominant_gap: 'UNEXPECTED_PRECIPITATION_OR_WIND', gap_counts: { UNEXPECTED_PRECIPITATION_OR_WIND: 20 } }, -31)).toMatchObject({ people: '사람들: 예상 못한 비·바람이 있어요', count: '(20명 중 20명)' });
  });
});

describe('gapDemoFromQuery', () => {
  it('없거나 모르면 null', () => {
    expect(gapDemoFromQuery('')).toBeNull();
    expect(gapDemoFromQuery('?gapdemo=zzz')).toBeNull();
  });
  it('상태를 만든다', () => {
    expect(gapView(gapDemoFromQuery('?gapdemo=mcold-5-5'))).toEqual({ kind: 'cold', strong: true, count: 5, total: 5 });
    expect(gapView(gapDemoFromQuery('?gapdemo=wet-20-20'))).toMatchObject({ kind: 'wet', count: 20, total: 20 });
    expect(gapView(gapDemoFromQuery('?gapdemo=few'))).toMatchObject({ kind: 'none', total: 1 });
    expect(gapView(gapDemoFromQuery('?gapdemo=split'))).toMatchObject({ kind: 'none', total: 4 });
    expect(gapView(gapDemoFromQuery('?gapdemo=none')).total).toBe(0);
  });
});

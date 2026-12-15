import { describe, expect, it } from 'vitest';
import type { PostReportResponse, WeatherReportHarnessOutput } from '../protocol';
import { FAILED_TEXT, LOST_TEXT, SLOW_NOTICE, lateResultText, outcomeUi, positionText } from './reportPendingModel';

const res = (over: Partial<PostReportResponse> = {}): PostReportResponse => ({
  report_id: 1, is_fallback: false, reward: null,
  result: { weather_mood: 'SUDDEN_RAIN' } as unknown as WeatherReportHarnessOutput, ...over,
});

describe('positionText', () => {
  it('대기 순번을 보여 주고 이상한 값은 1로, 99 넘으면 99+', () => {
    expect(positionText(24)).toBe('대기 순번 24번');
    expect(positionText(0)).toBe('대기 순번 1번');
    expect(positionText(Number.NaN)).toBe('대기 순번 1번');
    expect(positionText(250)).toBe('대기 순번 99+번');
  });
});

describe('lateResultText (창을 닫은 뒤 알림)', () => {
  it('정상 접수는 분위기, 선물이 있으면 소품 이름까지', () => {
    expect(lateResultText(res())).toMatch(/^제보가 접수됐어요/);
    const gift = lateResultText(res({ reward: { status: 'granted', trinket: { key: 'k', name: '노란 우산', desc: '', group: 'rain' }, is_new: true, granted_today: 1, daily_limit: 3, owned_count: 1, total: 72 } }));
    expect(gift).toContain('선물 노란 우산');
  });
  it('폴백은 반영되지 않았다고 알린다', () => {
    expect(lateResultText(res({ is_fallback: true }))).toContain('반영되지 않았어요');
  });
});

it('SLOW_NOTICE 는 20초 안내(창을 닫아도 알려 줌)', () => {
  expect(SLOW_NOTICE).toContain('알려 드려요');
});

describe('outcomeUi (창이 열려 있는지에 따른 화면 전환)', () => {
  it('열려 있으면 같은 창에서 결과 카드, 닫았으면 알림', () => {
    const o = { status: 'done', res: res() } as const;
    expect(outcomeUi(o, false)).toEqual({ kind: 'result', res: o.res });
    expect(outcomeUi(o, true)).toEqual({ kind: 'toast', text: lateResultText(o.res) });
  });
  it('실패·유실은 열려 있으면 실패 카드, 닫았으면 알림', () => {
    expect(outcomeUi({ status: 'failed' }, false)).toEqual({ kind: 'failure', text: FAILED_TEXT });
    expect(outcomeUi({ status: 'lost' }, true)).toEqual({ kind: 'toast', text: LOST_TEXT });
  });
});

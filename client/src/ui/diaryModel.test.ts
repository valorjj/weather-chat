import { describe, expect, it } from 'vitest';
import type { DiaryGroup, DiaryResponse, WeatherMood } from '../protocol';
import { MOOD_LABEL } from './labels';
import { DIARY_EMPTY_HINT, MOOD_SHORT, diaryView, moodShort, timeLabel } from './diaryModel';

const g = (slots: string[], mood: WeatherMood, keyword: string | null, count = 3, faint = false): DiaryGroup => ({ slots, mood, keyword, count, faint });
const resp = (flow: DiaryGroup[], current = 'DAY'): DiaryResponse => ({ region_code: 'SEOUL_GANGNAM', date: '2026-12-10', current_slot: current, flow, generated_at: '' });

describe('diaryModel', () => {
  it('불러오기 전은 loading, 흐름이 비면 empty', () => {
    expect(diaryView(null, '강남구').state).toBe('loading');
    expect(diaryView(resp([]), '강남구').state).toBe('empty');
    expect(DIARY_EMPTY_HINT).toContain('첫 제보');
  });

  it('흐름 문장: 아침 칼바람 → 낮 포근 → 저녁 쌀쌀', () => {
    const v = diaryView(resp([g(['MORNING'], 'BITING_COLD', '칼바람'), g(['DAY'], 'MILD_OK', '포근'), g(['EVENING'], 'CHILLY_WIND', '쌀쌀')]), '강남구');
    expect(v.state).toBe('flow');
    expect(v.line).toBe('오늘 강남구 · 아침 칼바람 → 낮 포근 → 저녁 쌀쌀');
  });

  it('합쳐진 시간대는 첫~끝 이름', () => {
    expect(timeLabel(['MORNING', 'DAY'])).toBe('아침~낮');
    expect(timeLabel(['NIGHT'])).toBe('밤');
    expect(timeLabel([])).toBe('');
  });

  it('지금 시간대가 들어 있는 칩만 강조, 1건은 흐리게', () => {
    const v = diaryView(resp([g(['MORNING', 'DAY'], 'MILD_OK', '포근'), g(['EVENING'], 'HOT', null, 1, true)], 'DAY'), '강남구');
    expect(v.chips.map((c) => c.now)).toEqual([true, false]);
    expect(v.chips.map((c) => c.faint)).toEqual([false, true]);
    expect(v.chips[1].word).toBe('');
    expect(v.chips[1].title).toContain('아직 적어요');
  });

  it('무드 라벨 표는 모든 무드를 덮고 4자 이하, 모르는 값은 패널 라벨·원문으로', () => {
    for (const m of Object.keys(MOOD_LABEL)) expect([...MOOD_SHORT[m as WeatherMood]].length).toBeLessThanOrEqual(4);
    expect(moodShort('SNOW_SLIPPERY')).toBe('눈·빙판');
    expect(moodShort('NEW_MOOD')).toBe('NEW_MOOD');
  });

  it('대표 단어가 무드 라벨과 같으면 단어 칸을 뺀다', () => {
    const v = diaryView(resp([g(['DAY'], 'MILD_OK', '포근')]), '강남구');
    expect(v.chips[0].word).toBe('');
  });

  it('흐름 필드가 이상해도 죽지 않는다', () => {
    expect(diaryView({ ...resp([]), flow: undefined as unknown as DiaryGroup[] }, '강남구').state).toBe('empty');
  });
});

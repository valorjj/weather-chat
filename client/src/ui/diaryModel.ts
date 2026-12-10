import type { DiaryGroup, DiaryResponse, WeatherMood } from '../protocol';
import { MOOD_LABEL } from './labels';

/** '오늘의 체감 기록'(ADR-131) 순수 모델: 서버가 준 흐름을 칩·한 줄 문장으로. LLM 없이 표 두 개로만 만든다 */

export const SLOT_LABEL: Record<string, string> = { DAWN: '새벽', MORNING: '아침', DAY: '낮', EVENING: '저녁', NIGHT: '밤' };

/** 무드 → 짧은 라벨(칩에 들어가도록 4자 이하). 표에 없는 값은 패널 무드 라벨로 대신한다 */
export const MOOD_SHORT: Record<WeatherMood, string> = {
  BITING_COLD: '칼바람',
  CHILLY_WIND: '쌀쌀',
  MILD_OK: '포근',
  HOT: '더움',
  HUMID_STUFFY: '후텁지근',
  SUDDEN_RAIN: '소나기',
  HEAVY_RAIN_WIND: '비바람',
  SNOW_SLIPPERY: '눈·빙판',
  UNCLEAR: '미정',
};

export const DIARY_EMPTY_HINT = '오늘 첫 제보를 남겨 보세요';
export const DIARY_LOADING = '기록을 불러오는 중…';

export interface DiaryChip {
  time: string; // '아침' 또는 합쳐진 '아침~낮'
  mood: string;
  word: string; // 대표 단어('' 이면 칸 없음)
  now: boolean; // 지금 시간대가 들어 있다
  faint: boolean; // 표본이 적다
  title: string;
}

export interface DiaryView {
  state: 'loading' | 'empty' | 'flow';
  chips: DiaryChip[];
  line: string; // 읽어 주는 문장: 오늘 강남구 · 아침 칼바람 → 낮 포근
}

export function timeLabel(slots: readonly string[]): string {
  const name = (s: string): string => SLOT_LABEL[s] ?? s;
  if (slots.length === 0) return '';
  return slots.length === 1 ? name(slots[0]) : `${name(slots[0])}~${name(slots[slots.length - 1])}`;
}

export function moodShort(mood: string): string {
  return (MOOD_SHORT as Record<string, string | undefined>)[mood] ?? (MOOD_LABEL as Record<string, string | undefined>)[mood] ?? mood;
}

function chipOf(g: DiaryGroup, current: string): DiaryChip {
  const time = timeLabel(g.slots);
  const mood = moodShort(g.mood);
  const kw = (g.keyword ?? '').trim();
  const word = kw === mood ? '' : kw; // 무드 라벨과 같은 말이면 한 번만
  const title = `${time} · ${MOOD_LABEL[g.mood] ?? mood}${word ? ` · '${word}'` : ''} (제보 ${g.count}건${g.faint ? ', 아직 적어요' : ''})`;
  return { time, mood, word, now: g.slots.includes(current), faint: g.faint, title };
}

/** d 가 null 이면 불러오는 중, 흐름이 비면 첫 제보 권유 */
export function diaryView(d: DiaryResponse | null, regionLabel: string): DiaryView {
  if (!d) return { state: 'loading', chips: [], line: '' };
  const flow = Array.isArray(d.flow) ? d.flow : [];
  if (flow.length === 0) return { state: 'empty', chips: [], line: '' };
  const chips = flow.map((g) => chipOf(g, d.current_slot));
  const line = `오늘 ${regionLabel} · ${chips.map((c) => `${c.time} ${c.mood}`).join(' → ')}`;
  return { state: 'flow', chips, line };
}

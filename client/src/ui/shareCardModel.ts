/** 지역 날씨 공유 카드(T78, ADR-165)의 띠 문구·링크·글자 맞춤 규칙. DOM·canvas 없이 시험할 수 있게 순수 함수로만 둔다 */
import type { BoardSnapshot, WeatherMood } from '../protocol';
import { MOOD_LABEL } from './labels';
import { skyLabel } from './kmaView';

export const CARD_SERVICE = '체감날씨';
const WEEKDAY = ['일', '월', '화', '수', '목', '금', '토'];
const KST_MS = 9 * 3600_000;
const MAX_WORDS = 4;
const MAX_WORD_CHARS = 6;

/** KST 기준 '12월 14일 (월) 14:05' */
export function cardWhen(ms: number): string {
  const d = new Date(ms + KST_MS);
  const hh = String(d.getUTCHours()).padStart(2, '0');
  const mm = String(d.getUTCMinutes()).padStart(2, '0');
  return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 (${WEEKDAY[d.getUTCDay()]}) ${hh}:${mm}`;
}

/** 장소 바로가기 링크. 같이 가기와 같은 `?p=<장소 id>` 규칙(placeFromSearch) */
export function cardLink(origin: string, placeId: string): string {
  return `${origin}/?p=${encodeURIComponent(placeId)}`;
}

export function cardFileName(placeId: string, ms: number): string {
  const d = new Date(ms + KST_MS);
  const p = (n: number): string => String(n).padStart(2, '0');
  const id = placeId.replace(/[^A-Za-z0-9_-]/g, '') || 'place';
  return `weather-card-${id}-${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}-${p(d.getUTCHours())}${p(d.getUTCMinutes())}.png`;
}

const deg = (v: number | null | undefined): string => (v === null || v === undefined ? '-' : `${Math.round(v)}°`);

export interface CardInput {
  /** 장소 이름(예 '강남역') */
  place: string;
  /** 날씨를 묶는 지역 이름(예 '강남구'). 장소 이름과 같으면 따로 안 적는다 */
  region: string;
  board: BoardSnapshot | null;
  nowMs: number;
  host: string;
}

export interface CardText {
  title: string;
  /** '강남구 · 12월 14일 (월) 14:05' */
  sub: string;
  weather: string;
  mood: string;
  /** 단어 칩들(길면 줄임표). 비면 words 줄 대신 빈 문구를 쓴다 */
  words: string[];
  wordsEmpty: string;
  wordsLabel: string;
  footer: string;
}

export function clip(text: string, max: number): string {
  const chars = Array.from(text.trim());
  return chars.length > max ? `${chars.slice(0, max - 1).join('')}…` : chars.join('');
}

/** 띠 한 줄 한 줄의 문구. 데이터가 없으면(제보 0건·기상청 수집 전) 어색하지 않은 안내로 바꾼다 */
export function cardText(i: CardInput): CardText {
  const k = i.board?.kma ?? null;
  let weather: string;
  if (k && k.temp_c !== null) {
    const feel = k.feels_like_c !== null && k.feels_like_c !== undefined ? ` · 체감 ${deg(k.feels_like_c)}` : '';
    const sky = k.sky || k.precip !== 'NONE' ? ` · ${skyLabel(k)}` : '';
    weather = `기상청 기온 ${deg(k.temp_c)}${feel}${sky}`;
  } else {
    weather = '기상청 날씨를 기다리는 중이에요';
  }
  const mood: WeatherMood | null = i.board && i.board.dominant_mood !== 'UNCLEAR' ? i.board.dominant_mood : null;
  const moodLine = mood ? `사람들은 '${MOOD_LABEL[mood]}'` : '아직 제보가 없어요. 첫 제보를 기다려요';
  const words = (i.board?.top_keywords ?? []).slice(0, MAX_WORDS).map((w) => clip(w.keyword, MAX_WORD_CHARS)).filter(Boolean);
  const title = i.place.trim() || i.region.trim() || '광장';
  const region = i.region.trim();
  const when = cardWhen(i.nowMs);
  return {
    title,
    sub: region && region !== title ? `${region} · ${when}` : when,
    weather,
    mood: moodLine,
    words,
    wordsLabel: '많이 쓴 단어',
    wordsEmpty: '아직 모인 단어가 없어요',
    footer: `${CARD_SERVICE} · ${i.host}`,
  };
}

/** 공유 창(Web Share)에 같이 실리는 글. 링크도 글 안에 넣는다(파일과 url 을 같이 받지 않는 앱이 있다) */
export function shareText(t: Pick<CardText, 'title' | 'weather'>, link: string): string {
  return `${t.title} 지금 날씨\n${t.weather}\n${link}`;
}

/** 글자 크기 후보(큰 것부터)를 차례로 재서 폭에 들어가는 첫 크기를 고른다. 다 안 들어가면 가장 작은 크기에서 줄임표 */
export function fitText(measure: (text: string, size: number) => number, text: string, maxW: number, sizes: readonly number[]): { text: string; size: number } {
  for (const s of sizes) if (measure(text, s) <= maxW) return { text, size: s };
  const size = sizes[sizes.length - 1];
  const chars = Array.from(text);
  while (chars.length > 1 && measure(`${chars.join('')}…`, size) > maxW) chars.pop();
  return { text: chars.length === Array.from(text).length ? text : `${chars.join('')}…`, size };
}

/** 단어 줄: '많이 쓴 단어  추워 패딩 …' 이 폭에 안 들어가면 뒤 단어부터 뺀다. 하나도 안 들어가면 첫 단어를 줄여서 */
export function fitWords(measure: (text: string) => number, label: string, words: readonly string[], maxW: number): string {
  const join = (list: readonly string[]): string => `${label}  ${list.map((w) => `#${w}`).join(' ')}`;
  for (let n = words.length; n >= 1; n--) {
    const line = join(words.slice(0, n));
    if (measure(line) <= maxW) return line;
  }
  const first = Array.from(words[0] ?? '');
  while (first.length > 1 && measure(join([`${first.join('')}…`])) > maxW) first.pop();
  return join([first.length === Array.from(words[0] ?? '').length ? first.join('') : `${first.join('')}…`]);
}

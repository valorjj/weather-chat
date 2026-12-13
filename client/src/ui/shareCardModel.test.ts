import { describe, expect, it } from 'vitest';
import type { BoardSnapshot, KmaSnapshot } from '../protocol';
import { cardFileName, cardLink, cardText, cardWhen, clip, fitText, fitWords, shareText } from './shareCardModel';
import { placeFromSearch } from '../net/places';

const kma = (o: Partial<KmaSnapshot> = {}): KmaSnapshot => ({
  source: 'kma', observed_at: '2026-12-14T14:00:00+09:00', temp_c: 7.4, feels_like_c: 3.6, rain_mm: null, precip: 'NONE', sky: 'CLEAR',
  humidity: null, wind_speed: null, wind_dir_deg: null, wind_dir_label: null, temp_min: null, temp_max: null, pop: null, hourly: [], fetched_at: '', stale: false, ...o,
});
const board = (o: Partial<BoardSnapshot> = {}): BoardSnapshot => ({
  region_code: 'SEOUL_GANGNAM', window_minutes: 60, top_keywords: [], active_props: [], prop_reporter_counts: {}, recent_reports: [],
  dominant_mood: 'UNCLEAR', generated_at: '', kma: null, ...o,
});
const NOW = Date.UTC(2026, 11, 14, 5, 5); // KST 14:05, 월요일
const base = { place: '강남역', region: '강남구', nowMs: NOW, host: 'example.test' };

describe('cardWhen / 링크 / 파일 이름', () => {
  it('KST 날짜·요일·시각', () => {
    expect(cardWhen(NOW)).toBe('12월 14일 (월) 14:05');
    expect(cardWhen(Date.UTC(2026, 11, 31, 15, 30))).toBe('1월 1일 (금) 00:30'); // UTC 31일 밤 = KST 다음 해 1일 0시
  });
  it('링크는 ?p=<id> 이고 placeFromSearch 가 되읽는다', () => {
    const link = cardLink('https://example.test', 'stn-yeoksam');
    expect(link).toBe('https://example.test/?p=stn-yeoksam');
    expect(placeFromSearch(new URL(link).search)).toBe('stn-yeoksam');
  });
  it('파일 이름에는 안전한 글자만', () => {
    expect(cardFileName('stn-yeoksam', NOW)).toBe('weather-card-stn-yeoksam-20261214-1405.png');
    expect(cardFileName('../가나', NOW)).toBe('weather-card-place-20261214-1405.png');
  });
});

describe('cardText', () => {
  it('기상청·분위기·단어가 다 있을 때', () => {
    const t = cardText({ ...base, board: board({ kma: kma(), dominant_mood: 'CHILLY_WIND', top_keywords: [{ keyword: '패딩', count: 3 }, { keyword: '추워', count: 2 }] }) });
    expect(t.title).toBe('강남역');
    expect(t.sub).toBe('강남구 · 12월 14일 (월) 14:05');
    expect(t.weather).toBe('기상청 기온 7° · 체감 4° · 맑음');
    expect(t.mood).toBe("사람들은 '쌀쌀한 바람'");
    expect(t.words).toEqual(['패딩', '추워']);
  });
  it('장소 이름이 지역 이름이면 지역을 또 적지 않는다', () => {
    expect(cardText({ ...base, place: '강남구', board: null }).sub).toBe('12월 14일 (월) 14:05');
  });
  it('데이터가 전혀 없어도 문구가 비지 않는다', () => {
    for (const b of [null, board(), board({ kma: kma({ temp_c: null }) })]) {
      const t = cardText({ ...base, board: b });
      expect(t.weather).toBe('기상청 날씨를 기다리는 중이에요');
      expect(t.mood).toBe('아직 제보가 없어요. 첫 제보를 기다려요');
      expect(t.words).toEqual([]);
      expect(t.wordsEmpty).not.toBe('');
    }
  });
  it('체감·하늘이 없으면 그 조각만 뺀다', () => {
    expect(cardText({ ...base, board: board({ kma: kma({ feels_like_c: null, sky: null }) }) }).weather).toBe('기상청 기온 7°');
    expect(cardText({ ...base, board: board({ kma: kma({ precip: 'RAIN' }) }) }).weather).toContain('비');
  });
  it('단어는 4개까지, 긴 단어는 6자에서 줄임표', () => {
    const kw = ['가', '나', '다', '라', '마'].map((k) => ({ keyword: k, count: 1 }));
    expect(cardText({ ...base, board: board({ top_keywords: kw }) }).words).toHaveLength(4);
    expect(clip('후텁지근하고습한날씨', 6)).toBe('후텁지근하…');
    expect(clip('추워', 6)).toBe('추워');
  });
  it('장소 이름이 비면 지역, 둘 다 비면 광장', () => {
    expect(cardText({ ...base, place: ' ', board: null }).title).toBe('강남구');
    expect(cardText({ ...base, place: '', region: '', board: null }).title).toBe('광장');
  });
  it('개인 정보가 될 만한 값(닉네임·최근 제보 원문)은 입력으로 받지 않는다', () => {
    const t = cardText({ ...base, board: board({ recent_reports: [{ nickname: '철수', text: '비밀' } as never] }) });
    expect(JSON.stringify(t)).not.toContain('철수');
  });
  it('공유 글에는 링크가 들어간다', () => {
    const t = cardText({ ...base, board: null });
    expect(shareText(t, 'https://x.test/?p=a')).toContain('https://x.test/?p=a');
  });
});

describe('글자 맞춤', () => {
  const m = (t: string, s: number): number => Array.from(t).length * s; // 글자 수 x 크기
  it('들어가는 가장 큰 크기를 고른다', () => {
    expect(fitText(m, '강남역', 500, [48, 36, 24])).toEqual({ text: '강남역', size: 48 });
    expect(fitText(m, '동대문역사문화공원역', 500, [48, 36, 24])).toEqual({ text: '동대문역사문화공원역', size: 48 }); // 10자 x 48 = 480
    expect(fitText(m, '동대문역사문화공원역점', 500, [48, 36, 24])).toEqual({ text: '동대문역사문화공원역점', size: 36 });
  });
  it('가장 작은 크기에도 안 들어가면 줄임표', () => {
    const r = fitText(m, '가'.repeat(40), 500, [48, 36, 24]);
    expect(r.size).toBe(24);
    expect(r.text.endsWith('…')).toBe(true);
    expect(m(r.text, 24)).toBeLessThanOrEqual(500);
  });
  it('단어 줄: 뒤 단어부터 뺀다', () => {
    const w = (t: string): number => Array.from(t).length * 10;
    expect(fitWords(w, '단어', ['가나', '다라', '마바'], 1000)).toBe('단어  #가나 #다라 #마바');
    expect(fitWords(w, '단어', ['가나', '다라', '마바'], 130)).toBe('단어  #가나 #다라');
    const tiny = fitWords(w, '단어', ['가나다라마바'], 80);
    expect(tiny.endsWith('…')).toBe(true);
    expect(w(tiny)).toBeLessThanOrEqual(80);
  });
});

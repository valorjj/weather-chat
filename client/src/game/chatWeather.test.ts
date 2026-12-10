import { describe, expect, it } from 'vitest';
import { hasWeatherWord } from './chatWeather';

describe('hasWeatherWord (ADR-097)', () => {
  it.each([
    '우산 필요', '비 와요', '지금 비오거든? 비와서 우산 챙겨야함', '추워요 장갑 필요', '눈 와요 미끄러워',
    '바람 너무 세요', '오늘 너무 더워요', '습해요', '미세먼지 심하네', '체감온도 낮아요', '날씨 좋다',
  ])('날씨 말: %s', (t) => expect(hasWeatherWord(t)).toBe(true));

  it.each(['안녕하세요', '점심 뭐 먹지', 'ㅋㅋㅋ', '비밀이야', '눈치 챙겨', '추천해 주세요', '준비 됐어?', '습니다', '   ', ''])(
    '날씨 말 아님: %s', (t) => expect(hasWeatherWord(t)).toBe(false),
  );
});

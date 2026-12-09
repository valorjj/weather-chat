import { describe, expect, it } from 'vitest';
import type { KmaSnapshot } from '../protocol';
import { NO_WEATHER, decideWeather, reportMood, sameWeather } from './weather';

const kma = (over: Partial<KmaSnapshot> = {}): KmaSnapshot => ({
  source: '기상청', observed_at: '2026-12-09T14:00:00+09:00', temp_c: 7, feels_like_c: 5,
  rain_mm: 0, precip: 'NONE', sky: 'CLEAR', humidity: 50, wind_speed: 2, wind_dir_deg: 0,
  wind_dir_label: '북풍', temp_min: 5, temp_max: 9, pop: 0, hourly: [],
  fetched_at: '2026-12-09T14:05:00+09:00', stale: false, ...over,
});

describe('reportMood', () => {
  it('표본이 2건 미만이면 null', () => {
    expect(reportMood({ SUDDEN_RAIN: 1 })).toBeNull();
    expect(reportMood({})).toBeNull();
    expect(reportMood(undefined)).toBeNull();
  });
  it('최다 분위기를 고른다 (UNCLEAR 제외)', () => {
    expect(reportMood({ SUDDEN_RAIN: 3, CHILLY_WIND: 1, UNCLEAR: 9 })).toBe('SUDDEN_RAIN');
  });
  it('최다가 날씨 효과 없는 분위기면 null', () => {
    expect(reportMood({ MILD_OK: 4, SUDDEN_RAIN: 2 })).toBeNull();
    expect(reportMood({ BITING_COLD: 3 })).toBeNull();
    expect(reportMood({ HOT: 4 })).toBeNull(); // 더위는 맑음 취급(새 효과 없음)
    expect(reportMood({ FUTURE_MOOD: 4 } as never)).toBeNull(); // 모르는 분위기도 안 깨진다
  });
  it('동률: dominant_mood가 후보면 그것, 아니면 눈에 띄는 순서', () => {
    expect(reportMood({ SUDDEN_RAIN: 2, SNOW_SLIPPERY: 2 }, 'SUDDEN_RAIN')).toBe('SUDDEN_RAIN');
    expect(reportMood({ SUDDEN_RAIN: 2, SNOW_SLIPPERY: 2 }, 'MILD_OK')).toBe('SNOW_SLIPPERY');
    expect(reportMood({ SUDDEN_RAIN: 2, MILD_OK: 2 }, null)).toBe('SUDDEN_RAIN');
  });
  it('최다 개수가 1이면(표본은 2건 이상) null', () => {
    expect(reportMood({ SUDDEN_RAIN: 1, SNOW_SLIPPERY: 1 })).toBeNull();
  });
});

describe('decideWeather', () => {
  it('아무 정보가 없으면 효과 없음', () => {
    expect(decideWeather({})).toEqual(NO_WEATHER);
    expect(decideWeather({ moodCounts: {}, kma: kma() })).toEqual(NO_WEATHER);
  });
  it('제보 다수 → 효과', () => {
    expect(decideWeather({ moodCounts: { SUDDEN_RAIN: 3 } })).toMatchObject({ precip: 'rain', windy: false, source: 'reports' });
    expect(decideWeather({ moodCounts: { HEAVY_RAIN_WIND: 2 } })).toMatchObject({ precip: 'heavy_rain', windy: true });
    expect(decideWeather({ moodCounts: { SNOW_SLIPPERY: 2 } })).toMatchObject({ precip: 'snow', windy: false });
    expect(decideWeather({ moodCounts: { CHILLY_WIND: 2 } })).toMatchObject({ precip: 'none', windy: true });
  });
  it('제보가 기상청보다 우선', () => {
    const r = decideWeather({ moodCounts: { SNOW_SLIPPERY: 2 }, kma: kma({ precip: 'RAIN' }) });
    expect(r.precip).toBe('snow');
    expect(r.label).toBe('눈 (제보 다수)');
  });
  it('제보가 적으면 기상청 강수로 기본값', () => {
    expect(decideWeather({ moodCounts: { SUDDEN_RAIN: 1 }, kma: kma({ precip: 'RAIN', rain_mm: 2 }) }))
      .toMatchObject({ precip: 'rain', source: 'kma', label: '비 (기상청)' });
    expect(decideWeather({ kma: kma({ precip: 'RAIN', rain_mm: 12 }) }).precip).toBe('heavy_rain');
    expect(decideWeather({ kma: kma({ precip: 'RAIN_SNOW' }) }).precip).toBe('snow');
    expect(decideWeather({ kma: kma({ precip: 'SNOW_FLURRY' }) }).precip).toBe('snow');
    expect(decideWeather({ kma: kma({ precip: 'DRIZZLE' }) }).precip).toBe('rain');
  });
  it('제보 다수가 무난이면 기상청으로', () => {
    expect(decideWeather({ moodCounts: { MILD_OK: 5 }, kma: kma({ precip: 'SNOW' }) }).precip).toBe('snow');
  });
  it('풍속 7m/s 이상이면 바람, 미만이면 맑음', () => {
    expect(decideWeather({ kma: kma({ wind_speed: 7 }) })).toMatchObject({ precip: 'none', windy: true, source: 'kma' });
    expect(decideWeather({ kma: kma({ wind_speed: 6.9 }) })).toEqual(NO_WEATHER);
    expect(decideWeather({ kma: kma({ wind_speed: null }) })).toEqual(NO_WEATHER);
  });
  it('기상청 비+강풍 → 바람 섞인 비, 제보 비 + 기상청 강풍도 바람 추가', () => {
    expect(decideWeather({ kma: kma({ precip: 'RAIN', wind_speed: 9 }) })).toMatchObject({ precip: 'rain', windy: true });
    expect(decideWeather({ moodCounts: { SUDDEN_RAIN: 2 }, kma: kma({ wind_speed: 8 }) })).toMatchObject({ precip: 'rain', windy: true });
  });
  it('제보가 바람뿐이면 기상청 강수를 더한다', () => {
    expect(decideWeather({ moodCounts: { CHILLY_WIND: 2 }, kma: kma({ precip: 'RAIN' }) })).toMatchObject({ precip: 'rain', windy: true });
  });
  it('stale 실황은 무시', () => {
    expect(decideWeather({ kma: kma({ precip: 'RAIN', stale: true }) })).toEqual(NO_WEATHER);
  });
  it('sameWeather', () => {
    expect(sameWeather(decideWeather({ moodCounts: { SUDDEN_RAIN: 2 } }), decideWeather({ kma: kma({ precip: 'RAIN' }) }))).toBe(true);
    expect(sameWeather(NO_WEATHER, decideWeather({ kma: kma({ wind_speed: 8 }) }))).toBe(false);
  });
});

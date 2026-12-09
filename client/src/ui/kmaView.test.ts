import { describe, expect, it } from 'vitest';
import type { KmaSnapshot } from '../protocol';
import { compareLine, fmtTemp, observedLabel, precipText, skyIcon, skyLabel, windText } from './kmaView';

const base: KmaSnapshot = {
  source: '기상청', observed_at: '2026-12-09T14:00:00+09:00', temp_c: 7.1, feels_like_c: 4.4,
  rain_mm: 0, precip: 'NONE', sky: 'CLOUDY', humidity: 69, wind_speed: 4.1, wind_dir_deg: 82,
  wind_dir_label: '동풍', temp_min: 6, temp_max: 8, pop: 30, hourly: [],
  fetched_at: '2026-12-09T15:08:02+09:00', stale: false,
};

describe('kmaView', () => {
  it('아이콘: 강수가 하늘보다 우선', () => {
    expect(skyIcon('RAIN', 'CLEAR')).toBe('🌧️');
    expect(skyIcon('NONE', 'CLEAR')).toBe('☀️');
    expect(skyIcon('NONE', null)).toBe('🌡️');
  });
  it('문구', () => {
    expect(skyLabel(base)).toBe('흐림');
    expect(skyLabel({ ...base, precip: 'SNOW' })).toBe('눈');
    expect(fmtTemp(4.4)).toBe('4°');
    expect(fmtTemp(null)).toBe('-');
    expect(precipText(base)).toBe('강수 없음');
    expect(precipText({ ...base, precip: 'RAIN', rain_mm: 0.1 })).toBe('비 1mm 미만');
    expect(precipText({ ...base, precip: 'RAIN', rain_mm: 2.5 })).toBe('비 2.5mm');
    expect(windText(base)).toBe('동풍 4.1m/s');
    expect(observedLabel(base.observed_at)).toBe('14시 기준');
  });
  it('기상청 vs 광장', () => {
    expect(compareLine(base, 'UNCLEAR')).toContain('기다려요');
    expect(compareLine({ ...base, feels_like_c: 14 }, 'BITING_COLD')).toContain('수치보다 춥게');
    expect(compareLine(base, 'BITING_COLD')).toContain('수치와 같은 느낌');
    expect(compareLine(base, 'SUDDEN_RAIN')).toContain('아직 강수 없음');
    expect(compareLine({ ...base, feels_like_c: 5 }, 'HOT')).toContain('수치보다 덥게');
    expect(compareLine({ ...base, feels_like_c: 30 }, 'HOT')).toContain('수치와 같은 느낌');
  });
});

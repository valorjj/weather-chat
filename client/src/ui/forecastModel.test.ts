import { describe, expect, it } from 'vitest';
import type { KmaForecast, KmaForecastDay, KmaForecastHour } from '../protocol';
import {
  amountOf, availableTabs, clockOf, currentIndex, dateLabel, daySummary, emptyMessage, fmtAmount, fmtDeg, fmtWind,
  footerText, forecastIconKey, hourAria, hourIcon, hourOf, initialTab, isNightHour, kstNow, pickDay, popBarFill,
  scaleTemps, stepLinePixels, stepTab, windArrowIndex,
} from './forecastModel';
import { arrowRows, iconRows } from './pixelDraw';

const hour = (h: number, over: Partial<KmaForecastHour> = {}, date = '2026-12-09'): KmaForecastHour => ({
  time: `${date}T${String(h).padStart(2, '0')}:00:00+09:00`, sky: 'CLEAR', precip: 'NONE', temp_c: 3, pop: 20,
  rain_mm: 0, snow_cm: 0, humidity: 50, wind_speed: 2, wind_dir_deg: 90, src: 'short', ...over,
});
const day = (date: string, hours: KmaForecastHour[], over: Partial<KmaForecastDay> = {}): KmaForecastDay =>
  ({ date, temp_min: -2, temp_max: 5, hours, ...over });
const fc = (days: KmaForecastDay[], over: Partial<KmaForecast> = {}): KmaForecast => ({
  source: '기상청', available: true, reason: null, announced_at: '2026-12-09T14:00:00+09:00',
  fetched_at: '2026-12-09T15:20:00+09:00', stale: false, days, ...over,
});
// 2026-12-09 15:20 KST
const NOW = Date.parse('2026-12-09T15:20:00+09:00');

describe('낮/밤 분류', () => {
  it('12월: 일몰 17시대 이후·일출 7시대 이전은 밤', () => {
    expect(isNightHour(12, 12)).toBe(false);
    expect(isNightHour(17, 12)).toBe(true); // 17:30 > 일몰 17.3
    expect(isNightHour(16, 12)).toBe(false);
    expect(isNightHour(7, 12)).toBe(true); // 7:30 < 일출 7.6
    expect(isNightHour(8, 12)).toBe(false);
    expect(isNightHour(2, 12)).toBe(true);
  });
  it('6월은 20시 직전까지 낮', () => {
    expect(isNightHour(19, 6)).toBe(false);
    expect(isNightHour(20, 6)).toBe(true);
    expect(isNightHour(4, 6)).toBe(true);
    expect(isNightHour(5, 6)).toBe(false); // 5:30 > 일출 5.2
  });
});

describe('아이콘 선택', () => {
  it('강수가 하늘보다 우선', () => {
    expect(forecastIconKey('RAIN', 'CLEAR', false)).toBe('rain');
    expect(forecastIconKey('DRIZZLE', null, true)).toBe('rain');
    expect(forecastIconKey('SHOWER', 'CLOUDY', false)).toBe('shower');
    expect(forecastIconKey('SNOW', 'CLOUDY', false)).toBe('snow');
    expect(forecastIconKey('SNOW_FLURRY', null, false)).toBe('snow');
    expect(forecastIconKey('RAIN_SNOW', 'CLOUDY', false)).toBe('sleet');
    expect(forecastIconKey('DRIZZLE_SNOW', null, false)).toBe('sleet');
  });
  it('맑음·구름많음은 밤이면 달 계열, 흐림은 그대로', () => {
    expect(forecastIconKey('NONE', 'CLEAR', false)).toBe('sun');
    expect(forecastIconKey('NONE', 'CLEAR', true)).toBe('moon');
    expect(forecastIconKey('NONE', 'PARTLY_CLOUDY', false)).toBe('partly');
    expect(forecastIconKey('NONE', 'PARTLY_CLOUDY', true)).toBe('partlyNight');
    expect(forecastIconKey('NONE', 'CLOUDY', true)).toBe('cloud');
    expect(forecastIconKey('NONE', null, false)).toBe('unknown');
  });
  it('칸의 시각으로 밤을 판단', () => {
    expect(hourIcon(hour(13))).toBe('sun');
    expect(hourIcon(hour(22))).toBe('moon');
  });
  it('모든 아이콘이 8x8 비트맵', () => {
    for (const k of ['sun', 'moon', 'partly', 'partlyNight', 'cloud', 'rain', 'shower', 'snow', 'sleet', 'unknown'] as const) {
      const rows = iconRows(k);
      expect(rows).toHaveLength(8);
      for (const r of rows) expect(r).toHaveLength(8);
    }
  });
});

describe('날짜·탭', () => {
  const f = fc([day('2026-12-09', [hour(15), hour(16)]), day('2026-12-10', [hour(9, {}, '2026-12-10')])]);
  it('KST 날짜 계산(UTC 날짜 경계)', () => {
    expect(kstNow(Date.parse('2026-12-09T16:00:00Z'))).toEqual({ date: '2026-12-10', hour: 1 });
    expect(kstNow(NOW)).toEqual({ date: '2026-12-09', hour: 15 });
  });
  it('오늘·내일 선택, 어긋난 캐시는 해당 날 없음', () => {
    expect(pickDay(f, 'today', NOW)?.date).toBe('2026-12-09');
    expect(pickDay(f, 'tomorrow', NOW)?.date).toBe('2026-12-10');
    const later = Date.parse('2026-12-10T08:00:00+09:00'); // 하루 지난 캐시
    expect(pickDay(f, 'today', later)?.date).toBe('2026-12-10');
    expect(pickDay(f, 'tomorrow', later)).toBeNull();
    expect(availableTabs(f, later)).toEqual(['today']);
    expect(pickDay(null, 'today', NOW)).toBeNull();
    expect(pickDay(fc([], { available: false }), 'today', NOW)).toBeNull();
  });
  it('초기 탭: 오늘 데이터가 없으면 내일', () => {
    expect(initialTab(f, NOW)).toBe('today');
    expect(initialTab(fc([day('2026-12-10', [hour(9, {}, '2026-12-10')])]), NOW)).toBe('tomorrow');
  });
  it('←→ 탭 전환, 끝에서는 그대로', () => {
    expect(stepTab('today', 'ArrowRight')).toBe('tomorrow');
    expect(stepTab('tomorrow', 'ArrowRight')).toBe('tomorrow');
    expect(stepTab('tomorrow', 'ArrowLeft')).toBe('today');
    expect(stepTab('today', 'ArrowLeft')).toBe('today');
    expect(stepTab('today', 'Enter')).toBe('today');
  });
  it('현재 시각 칸', () => {
    const d = day('2026-12-09', [hour(14), hour(15), hour(16)]);
    expect(currentIndex(d, NOW)).toBe(1);
    expect(currentIndex(day('2026-12-10', [hour(15, {}, '2026-12-10')]), NOW)).toBe(-1);
    expect(currentIndex(day('2026-12-09', [hour(9)]), NOW)).toBe(-1);
  });
  it('문자열', () => {
    expect(dateLabel('2026-12-09')).toBe('12/9 수');
    expect(hourOf('2026-12-09T05:00:00+09:00')).toBe(5);
    expect(hourOf('bad')).toBeNull();
    expect(clockOf('2026-12-09T14:00:00+09:00')).toBe('14:00');
    expect(clockOf(null)).toBe('');
  });
});

describe('요약', () => {
  it('강수가 있으면 가장 많은 강수 아이콘, 없으면 낮 하늘', () => {
    const wet = day('d', [hour(9), hour(14, { precip: 'RAIN' }), hour(15, { precip: 'RAIN' }), hour(16, { precip: 'SNOW' })]);
    expect(daySummary(wet).icon).toBe('rain');
    const dry = day('d', [hour(2, { sky: 'CLOUDY' }), hour(10, { sky: 'PARTLY_CLOUDY' }), hour(12, { sky: 'PARTLY_CLOUDY' }), hour(14, { sky: 'CLEAR' })]);
    expect(daySummary(dry).icon).toBe('partly'); // 밤(2시) 흐림은 대표 판단에서 제외
  });
  it('최저·최고·최대 강수확률, TMN/TMX 없으면 시간별에서', () => {
    const s = daySummary(day('d', [hour(9, { temp_c: 1, pop: 10 }), hour(10, { temp_c: 6, pop: 70 })], { temp_min: null, temp_max: null }));
    expect([s.min, s.max, s.maxPop]).toEqual([1, 6, 70]);
    expect(daySummary(day('d', [hour(9)])).min).toBe(-2);
  });
  it('데이터가 비면 정보 없음', () => {
    expect(daySummary(day('d', [], { temp_min: null, temp_max: null })).icon).toBe('unknown');
  });
});

describe('표시 문자열', () => {
  it('기온·강수량·바람', () => {
    expect(fmtDeg(3.6)).toBe('4°');
    expect(fmtDeg(-0.4)).toBe('0°');
    expect(fmtDeg(-2.6)).toBe('-3°');
    expect(fmtDeg(null)).toBe('-');
    expect(fmtAmount(0)).toBe('-');
    expect(fmtAmount(null)).toBe('-');
    expect(fmtAmount(0.1)).toBe('<1');
    expect(fmtAmount(2)).toBe('2');
    expect(fmtAmount(2.54)).toBe('2.5');
    expect(fmtWind(2)).toBe('2');
    expect(fmtWind(3.46)).toBe('3.5');
    expect(fmtWind(null)).toBe('-');
  });
  it('눈이면 적설 cm', () => {
    expect(amountOf(hour(9, { precip: 'SNOW', snow_cm: 1.5 }))).toEqual({ text: '1.5', unit: 'cm' });
    expect(amountOf(hour(9, { precip: 'RAIN', rain_mm: 4 }))).toEqual({ text: '4', unit: 'mm' });
    expect(amountOf(hour(9, { precip: 'SNOW', snow_cm: 0, rain_mm: 0.1 }))).toEqual({ text: '<1', unit: 'mm' });
  });
  it('바람 화살표는 불어 가는 방향(VEC+180)', () => {
    expect(windArrowIndex(0)).toBe(4); // 북풍 → 남쪽으로
    expect(windArrowIndex(90)).toBe(6); // 동풍 → 서쪽으로
    expect(windArrowIndex(315)).toBe(3); // 북서풍 → 남동쪽으로
    expect(windArrowIndex(180)).toBe(0);
    expect(windArrowIndex(null)).toBeNull();
  });
  it('화살표 8방향 비트맵은 서로 다르다', () => {
    const set = new Set([0, 1, 2, 3, 4, 5, 6, 7].map((i) => arrowRows(i).join('/')));
    expect(set.size).toBe(8);
    expect(arrowRows(2)).toHaveLength(7);
  });
  it('확률 막대', () => {
    expect(popBarFill(0, 5)).toBe(0);
    expect(popBarFill(60, 5)).toBe(3);
    expect(popBarFill(100, 5)).toBe(5);
    expect(popBarFill(null, 5)).toBe(0);
  });
  it('안내·출처·읽기 문구', () => {
    expect(emptyMessage(null)).toContain('불러오지 못했어요');
    expect(emptyMessage(fc([], { available: false, reason: 'disabled' }))).toContain('쓰지 않고');
    expect(emptyMessage(fc([], { available: false, reason: 'pending' }))).toContain('받아 오는 중');
    expect(emptyMessage(fc([], { available: false, reason: 'no_data' }))).toContain('아직');
    expect(footerText(fc([]))).toBe('출처: 기상청 · 발표 14:00');
    expect(footerText(fc([], { stale: true }))).toContain('지연');
    expect(footerText(fc([], { announced_at: null }))).toBe('출처: 기상청');
    expect(hourAria(hour(15, { pop: 60, precip: 'RAIN', rain_mm: 2 }))).toBe('15시, 비, 기온 3°, 강수확률 60%, 강수 2mm, 바람 2m/s');
  });
});

describe('기온 계단 그래프', () => {
  it('높은 기온일수록 위(작은 y), 값 없는 칸은 null', () => {
    const ys = scaleTemps([0, 10, null, 5], 24);
    expect(ys[1]!).toBeLessThan(ys[3]!);
    expect(ys[3]!).toBeLessThan(ys[0]!);
    expect(ys[2]).toBeNull();
    expect(Math.min(...ys.filter((v): v is number => v !== null))).toBeGreaterThanOrEqual(0);
    expect(Math.max(...ys.filter((v): v is number => v !== null))).toBeLessThan(24);
  });
  it('기온이 거의 같아도 납작해지지 않고 한가운데로', () => {
    const ys = scaleTemps([3, 3, 3], 24);
    expect(new Set(ys).size).toBe(1);
    expect(scaleTemps([null, null], 24)).toEqual([null, null]);
    const near = scaleTemps([3, 4], 24);
    expect(near[0]! - near[1]!).toBeLessThan(10); // 최소 6도 범위라 1도 차이는 작게
  });
  it('계단: 칸마다 가로, 칸 경계는 세로로 이음', () => {
    const px = stepLinePixels([5, 10], 20, 2);
    const has = (x: number, y: number): boolean => px.some(([a, b]) => a === x && b === y);
    expect(has(5, 5)).toBe(true);
    expect(has(5, 6)).toBe(true);
    expect(has(25, 10)).toBe(true);
    expect(has(19, 8)).toBe(true); // 세로 이음
    expect(has(20, 8)).toBe(true);
    expect(stepLinePixels([null, null], 20)).toEqual([]);
    // 사이에 null이 끼면 잇지 않는다
    expect(stepLinePixels([5, null, 5], 20).some(([x]) => x === 19)).toBe(false);
  });
});

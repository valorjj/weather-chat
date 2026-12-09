import { describe, expect, it } from 'vitest';
import type { KmaSnapshot } from '../protocol';
import { BILLBOARD_H, BILLBOARD_W, billboardFrames, billboardIcon, renderBillboard, textWidth } from './billboard';

const kma = (over: Partial<KmaSnapshot> = {}): KmaSnapshot => ({
  source: '기상청', observed_at: '2026-12-09T14:00:00+09:00', temp_c: 7.4, feels_like_c: 4.6,
  rain_mm: 0, precip: 'NONE', sky: 'CLOUDY', humidity: 50, wind_speed: 2, wind_dir_deg: 0,
  wind_dir_label: '북풍', temp_min: 5, temp_max: 9, pop: 0, hourly: [],
  fetched_at: '2026-12-09T14:05:00+09:00', stale: false, ...over,
});

describe('billboard', () => {
  it('아이콘: 강수가 하늘보다 우선', () => {
    expect(billboardIcon('RAIN', 'CLEAR')).toBe('rain');
    expect(billboardIcon('SHOWER', null)).toBe('rain');
    expect(billboardIcon('RAIN_SNOW', 'CLOUDY')).toBe('snow');
    expect(billboardIcon('NONE', 'CLEAR')).toBe('sun');
    expect(billboardIcon('NONE', 'PARTLY_CLOUDY')).toBe('partly');
    expect(billboardIcon('NONE', 'CLOUDY')).toBe('cloud');
    expect(billboardIcon('NONE', null)).toBe('none');
  });
  it('화면: 기온(정수 반올림) → 체감 번갈아', () => {
    const f = billboardFrames(kma());
    expect(f.map((x) => x.text)).toEqual(['7°', '5°']);
    expect(f[0].icon).toBe('cloud');
    expect(f[1].icon).toBe('thermo');
  });
  it('체감이 같거나 없으면 한 장, 음수도 표시', () => {
    expect(billboardFrames(kma({ feels_like_c: 7.2 }))).toHaveLength(1);
    expect(billboardFrames(kma({ feels_like_c: null }))).toHaveLength(1);
    expect(billboardFrames(kma({ temp_c: -3.4, feels_like_c: -3.4 }))[0].text).toBe('-3°');
  });
  it('실황 없음·stale·기온 null이면 --°', () => {
    for (const k of [null, undefined, kma({ stale: true }), kma({ temp_c: null })]) {
      const f = billboardFrames(k);
      expect(f).toHaveLength(1);
      expect(f[0]).toMatchObject({ text: '--°', icon: 'none' });
    }
  });
  it('픽셀은 패널 안 정수 좌표, 글자 폭이 아이콘 영역과 겹치지 않음', () => {
    for (const text of ['--°', '7°', '-12°', '38°']) {
      expect(textWidth(text)).toBeLessThanOrEqual(26);
      const px = renderBillboard({ icon: 'sun', text, color: '#fff' });
      expect(px.length).toBeGreaterThan(BILLBOARD_W * BILLBOARD_H * 0.8);
      for (const [x, y] of px) {
        expect(Number.isInteger(x) && Number.isInteger(y)).toBe(true);
        expect(x).toBeGreaterThanOrEqual(0); expect(x).toBeLessThan(BILLBOARD_W);
        expect(y).toBeGreaterThanOrEqual(0); expect(y).toBeLessThan(BILLBOARD_H);
      }
      const glyph = px.filter((p) => p[2] === '#fff');
      expect(Math.min(...glyph.map((p) => p[0]))).toBeGreaterThanOrEqual(15);
    }
  });
});

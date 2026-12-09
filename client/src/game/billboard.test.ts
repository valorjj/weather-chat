import { describe, expect, it } from 'vitest';
import type { KmaSnapshot } from '../protocol';
import { BILLBOARD_H, BILLBOARD_LABEL_BOTTOM, BILLBOARD_LABEL_TOP, BILLBOARD_W, type BillboardItem, billboardFrame, billboardIcon, billboardLabel, billboardLabels, itemWidth, renderBillboard } from './billboard';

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
  it('화면: 기온(정수 반올림)과 체감을 한 장에 나란히', () => {
    const f = billboardFrame(kma());
    expect(f.items.map((x) => x.text)).toEqual(['7°', '5°']);
    expect(f.items[0]).toMatchObject({ icon: 'cloud', color: '#ffcf5a' });
    expect(f.items[1]).toMatchObject({ icon: 'thermo', color: '#6fd8ff' });
  });
  it('체감이 같거나 없으면 기온만(가운데), 음수도 표시', () => {
    expect(billboardFrame(kma({ feels_like_c: 7.2 })).items).toHaveLength(1);
    expect(billboardFrame(kma({ feels_like_c: null })).items).toHaveLength(1);
    expect(billboardFrame(kma({ temp_c: -3.4, feels_like_c: -3.4 })).items[0].text).toBe('-3°');
  });
  it('낭독 문구', () => {
    expect(billboardLabel(kma())).toBe('기온 7도, 체감온도 5도');
    expect(billboardLabel(kma({ feels_like_c: null }))).toBe('기온 7도');
    expect(billboardLabel(null)).toBe('기온 정보 없음');
  });
  it('전광판 안 라벨: 두 개면 기온·체감온도, 같으면 기온만, 실황 없음은 없음', () => {
    const two = billboardLabels(billboardFrame(kma()));
    expect(two.map((l) => l.text)).toEqual(['기온', '체감온도']);
    expect(two.map((l) => l.color)).toEqual(['#ffcf5a', '#6fd8ff']);
    expect(two[0].cx).toBeLessThan(two[1].cx);
    for (const l of two) { expect(l.cx).toBeGreaterThan(2); expect(l.cx).toBeLessThan(BILLBOARD_W - 2); }
    expect(billboardLabels(billboardFrame(kma({ feels_like_c: 7 })))[0].cx).toBe(BILLBOARD_W / 2); // 기온만이면 가운데
    expect(BILLBOARD_LABEL_TOP).toBeGreaterThan(5 + 14); // 숫자 줄 아래
    expect(BILLBOARD_LABEL_BOTTOM).toBeLessThanOrEqual(BILLBOARD_H - 2); // 테두리 안
    expect(billboardLabels(billboardFrame(kma({ feels_like_c: 7 }))).map((l) => l.text)).toEqual(['기온']);
    expect(billboardLabels(billboardFrame(null))).toEqual([]);
  });
  it('실황 없음·stale·기온 null이면 --°', () => {
    for (const k of [null, undefined, kma({ stale: true }), kma({ temp_c: null })]) {
      const f = billboardFrame(k);
      expect(f.items).toHaveLength(1);
      expect(f.items[0]).toMatchObject({ text: '--°', icon: 'none' });
    }
  });
  it('픽셀은 패널 안 정수 좌표, 영하·두 자리도 겹침 없이 들어간다', () => {
    for (const [t, f] of [['--', ''], ['7', '5'], ['-12', '-15'], ['38', '-9'], ['-12', '']] as const) {
      const items: BillboardItem[] = [{ icon: 'sun', text: `${t}°`, color: '#fff' }];
      if (f) items.push({ icon: 'thermo', text: `${f}°`, color: '#0ff' });
      for (const it of items) expect(itemWidth(it)).toBeLessThanOrEqual(52); // 칸 폭
      const px = renderBillboard({ items });
      expect(px.length).toBeGreaterThan(BILLBOARD_W * BILLBOARD_H * 0.8);
      // 글자 라벨 띠(숫자 아래)에는 숫자·아이콘 픽셀이 없다
      for (const [, y, c] of px) if (c === '#fff' || c === '#0ff') expect(y).toBeLessThan(BILLBOARD_LABEL_TOP);
      for (const [x, y] of px) {
        expect(Number.isInteger(x) && Number.isInteger(y)).toBe(true);
        expect(x).toBeGreaterThanOrEqual(0); expect(x).toBeLessThan(BILLBOARD_W);
        expect(y).toBeGreaterThanOrEqual(0); expect(y).toBeLessThan(BILLBOARD_H);
      }
      const glyph = px.filter((p) => p[2] === '#fff' || p[2] === '#0ff');
      expect(Math.min(...glyph.map((p) => p[0]))).toBeGreaterThanOrEqual(2);
      expect(Math.max(...glyph.map((p) => p[0]))).toBeLessThan(BILLBOARD_W - 2);
    }
  });
  it('가장 넓은 값(두 자리 음수 둘)도 아이콘·숫자가 안쪽 테두리와 3px 이상 떨어진다', () => {
    // 실제 화면 확인(2026-12-10, 데모 -18°/-31°)에서 108px 판은 여유 1px로 테두리에 붙어 보였다
    const cases = [
      kma({ temp_c: -18, feels_like_c: -30.9 }), kma({ temp_c: -28, feels_like_c: -39 }),
      kma({ temp_c: -10, feels_like_c: -10 }), kma({ temp_c: 38, feels_like_c: 45 }),
    ];
    for (const k of cases) {
      const px = renderBillboard(billboardFrame(k));
      const chrome = new Set(px.filter(([x, y]) => (x === 0 && y === 0) || (x === 1 && y === 1) || (x === 2 && y === 2)).map((p) => p[2]));
      const content = px.filter((p) => !chrome.has(p[2]));
      expect(content.length).toBeGreaterThan(0);
      const xs = content.map((p) => p[0]);
      // 안쪽 배경은 x 2..W-3 → 내용은 x ≥ 5, x ≤ W-6
      expect(Math.min(...xs)).toBeGreaterThanOrEqual(5);
      expect(Math.max(...xs)).toBeLessThanOrEqual(BILLBOARD_W - 6);
    }
  });
});

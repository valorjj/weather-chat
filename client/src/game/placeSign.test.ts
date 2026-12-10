import { describe, expect, it } from 'vitest';
import {
  LINE_STYLES, placeSignInfoOf, ellipsize, layoutAreaSign, layoutStationSign, roundedRuns, splitName, wrapWords,
  type DrawOp, type Measure, type PlaceSignInfo,
} from './placeSign';
import { AREA_PALETTE } from '../ui/regionPalette';

/** 갈무리 근사: 한글·화살표·말줄임은 글자 크기만큼, 영문·숫자·기호는 6/11 (실측 11px 영문 33자 ≈ 212px 와 비슷) */
const measure: Measure = (t, px) => [...t].reduce((a, c) => a + (c.charCodeAt(0) > 0x7f ? px : Math.round((px * 6) / 11)), 0);

const DDP: PlaceSignInfo = { type: 'station', text: '동대문역사문화공원', en: 'Dongdaemun History & Culture Park', lines: ['2', '4', '5', '신분당', '9'], prev: '신당', next: '충무로' };
const ISU: PlaceSignInfo = { type: 'station', text: '총신대입구(이수)', en: 'Chongshin Univ. (Isu)', lines: ['4', '7'], prev: '동작', next: '남성' };
const DMC: PlaceSignInfo = { type: 'station', text: '디지털미디어시티', en: 'Digital Media City', lines: ['6', '경의중앙', '공항철도'], prev: '증산', next: '월드컵경기장' };
const GANGNAM: PlaceSignInfo = { type: 'station', text: '강남', en: 'Gangnam', lines: ['2', '신분당'], prev: '역삼', next: '교대' };

const bbox = (o: DrawOp) => (o.op === 'text' ? { x: o.x, y: o.y, w: o.w, h: o.px } : { x: o.x, y: o.y, w: o.w, h: o.h });

/** 모든 명령이 판 안쪽(테두리 제외)에 들어가고 서로 겹치지 않는다 */
function expectInside(l: { w: number; h: number; ops: DrawOp[] }, edge = 2): void {
  for (const o of l.ops) {
    if (o.op === 'plate') continue;
    const b = bbox(o);
    expect(b.x, JSON.stringify(o)).toBeGreaterThanOrEqual(edge);
    expect(b.y, JSON.stringify(o)).toBeGreaterThanOrEqual(edge);
    expect(b.x + b.w, JSON.stringify(o)).toBeLessThanOrEqual(l.w - edge);
    expect(b.y + b.h, JSON.stringify(o)).toBeLessThanOrEqual(l.h - edge);
    expect(Number.isInteger(b.x) && Number.isInteger(b.y)).toBe(true);
  }
}
const texts = (l: { ops: DrawOp[] }) => l.ops.filter((o): o is Extract<DrawOp, { op: 'text' }> => o.op === 'text');

describe('역 이름판 레이아웃: 폭 단계와 줄바꿈 (ADR-086)', () => {
  it('짧은 이름은 144 폭 한 줄에 칩 2개가 나란히', () => {
    const l = layoutStationSign(GANGNAM, measure);
    expect(l.w).toBe(144);
    const name = texts(l).find((t) => t.text === '강남')!;
    expect(name.px).toBe(22);
    const chip = texts(l).find((t) => t.text === '2')!;
    expect(chip.x).toBeGreaterThan(name.x + name.w);
    expectInside(l);
  });
  it('이름이 144에 안 들어가면 176 폭으로 넓힌다(글자는 22px 그대로)', () => {
    const l = layoutStationSign({ ...GANGNAM, text: '서울대입구역', lines: ['2'] }, measure);
    expect(l.w).toBe(176);
    expect(texts(l).find((t) => t.text === '서울대입구역')!.px).toBe(22);
    expectInside(l);
  });
  it('최악: 동대문역사문화공원 + 영문 + 칩 3개 + +2 — 176 폭, 이름 2줄, 칩은 마지막 이름 줄 옆, 영문 2줄', () => {
    const l = layoutStationSign(DDP, measure);
    expect(l.w).toBe(176);
    const names = texts(l).filter((t) => t.px === 22);
    expect(names.map((t) => t.text).join('')).toBe('동대문역사문화공원');
    expect(names).toHaveLength(2);
    expect(texts(l).some((t) => t.text === '+2')).toBe(true);
    expect(texts(l).filter((t) => ['2', '4', '5'].includes(t.text))).toHaveLength(3);
    const en = texts(l).filter((t) => t.px === 11 && /[A-Za-z]/.test(t.text) && t.text.length > 3);
    expect(en.map((t) => t.text).join(' ')).toBe('Dongdaemun History & Culture Park');
    expectInside(l);
  });
  it('총신대입구(이수): 괄호 앞에서 두 줄', () => {
    const l = layoutStationSign(ISU, measure);
    expect(texts(l).filter((t) => t.px === 22).map((t) => t.text)).toEqual(['총신대입구', '(이수)']);
    expectInside(l);
  });
  it('디지털미디어시티: 176 폭, 칩 3개', () => {
    const l = layoutStationSign(DMC, measure);
    expect(l.w).toBe(176);
    expect(texts(l).filter((t) => ['6', '경', '공'].includes(t.text))).toHaveLength(3);
    expectInside(l);
  });
  it('영문이 2줄로도 안 들어가면(긴 단어) 영문 줄을 생략한다', () => {
    const l = layoutStationSign({ ...GANGNAM, en: 'Supercalifragilisticexpialidocious-Station' }, measure);
    expect(texts(l).some((t) => /Super/.test(t.text))).toBe(false);
    expectInside(l);
  });
  it('이전·다음 띠: 긴 이름은 …로 줄이고 두 글자는 겹치지 않는다', () => {
    const l = layoutStationSign({ ...GANGNAM, prev: '동대문역사문화공원', next: '디지털미디어시티' }, measure);
    const band = texts(l).filter((t) => t.text.includes('←') || t.text.includes('→'));
    expect(band).toHaveLength(2);
    const [p, n] = band.sort((a, b) => a.x - b.x);
    expect(p.x + p.w).toBeLessThanOrEqual(n.x);
    expect(p.text.startsWith('← ') && n.text.endsWith(' →')).toBe(true);
    expectInside(l);
  });
  it('이전·다음 역이나 영문·칩이 없어도 깨지지 않는다', () => {
    const l = layoutStationSign({ type: 'station', text: '강남' }, measure);
    expect(l.w).toBe(144);
    expect(texts(l)).toHaveLength(1);
    expectInside(l);
  });
  it('칩은 최대 3개, 4개 이상이면 +N', () => {
    const l = layoutStationSign({ ...GANGNAM, lines: ['1', '2', '3', '4', '5', '6', '7'] }, measure);
    expect(texts(l).filter((t) => t.w === 11 && /^[1-7]$/.test(t.text))).toHaveLength(3);
    expect(texts(l).some((t) => t.text === '+4')).toBe(true);
  });
  it('밝은 노선 색(9호선)은 짙은 테두리 칩, 어두운 색은 테두리 없음', () => {
    const l9 = layoutStationSign({ ...GANGNAM, lines: ['9'] }, measure);
    expect(l9.ops.filter((o) => o.op === 'rect' && o.color === '#2a2f3a')).toHaveLength(1);
    const l2 = layoutStationSign({ ...GANGNAM, lines: ['2'] }, measure);
    expect(l2.ops.filter((o) => o.op === 'rect' && o.color === '#2a2f3a')).toHaveLength(0);
  });
  it('높이는 내용에 따라 달라지지만 최악도 100px 안', () => {
    expect(layoutStationSign(GANGNAM, measure).h).toBeLessThan(layoutStationSign(DDP, measure).h);
    expect(layoutStationSign(DDP, measure).h).toBeLessThanOrEqual(100);
  });
  it('슬롯 높이(80)를 넘으면 띠 → 영문 순으로 뺀다. 최악(동대문역사문화공원)은 영문 2줄까지 슬롯 안에 들어간다', () => {
    for (const info of [DDP, ISU, DMC, GANGNAM]) expect(layoutStationSign(info, measure, 80).h).toBeLessThanOrEqual(80);
    const worst = layoutStationSign(DDP, measure, 80);
    expect(texts(worst).filter((t) => t.px === 22).map((t) => t.text)).toEqual(['동대문역사', '문화공원']);
    expect(texts(worst).some((t) => /Culture/.test(t.text))).toBe(true);
    expect(texts(worst).some((t) => t.text.includes('←'))).toBe(false); // 띠는 뺌
    const tall = layoutStationSign(DDP, measure, 60); // 더 좁으면 영문도 뺀다
    expect(texts(tall).some((t) => /Culture/.test(t.text))).toBe(false);
    expect(texts(tall).filter((t) => t.px === 22)).toHaveLength(2);
  });
  it('슬롯이 넉넉하면 띠까지 모두 보인다', () => {
    expect(texts(layoutStationSign(GANGNAM, measure, 80)).some((t) => t.text.includes('→'))).toBe(true);
  });
});

describe('구·시 표지 레이아웃 (ADR-087)', () => {
  const gu = (text: string, la: PlaceSignInfo['livingArea']): PlaceSignInfo => ({ type: 'gu', text, livingArea: la, group: 'seoul' });
  it('영등포구·서대문구: 서울특별시, 생활권 색, 글자는 22px', () => {
    for (const [t, la] of [['영등포구', 'sw'], ['서대문구', 'nw']] as const) {
      const l = layoutAreaSign(gu(t, la), measure);
      expect(texts(l).find((x) => x.text === t)!.px).toBe(22);
      expect(texts(l).some((x) => x.text === '서울특별시')).toBe(true);
      const plate = l.ops[0] as Extract<DrawOp, { op: 'plate' }>;
      expect(plate.fill).toBe(AREA_PALETTE[la].bg);
      expectInside({ w: l.w, h: l.h - 4, ops: l.ops.filter((o) => o.op !== 'rect' || o.y < l.h - 4) }, 2);
    }
  });
  it('시흥시·광명시: 경기도, 경기 색', () => {
    for (const t of ['시흥시', '광명시']) {
      const l = layoutAreaSign({ type: 'city', text: t, group: 'gyeonggi', livingArea: null }, measure);
      expect(texts(l).some((x) => x.text === '경기도')).toBe(true);
      expect((l.ops[0] as Extract<DrawOp, { op: 'plate' }>).fill).toBe(AREA_PALETTE.gyeonggi.bg);
      expect(l.w).toBe(96);
    }
  });
  it('생활권 5색 + 경기 1색, 서로 다르다', () => {
    expect(new Set(Object.values(AREA_PALETTE).map((p) => p.bg)).size).toBe(6);
  });
  it('폭은 정해진 단계 중 하나', () => {
    for (const t of ['중구', '서대문구', '영등포구']) expect([96, 112, 144, 176]).toContain(layoutAreaSign(gu(t, 'ne'), measure).w);
  });
});

describe('placeSignInfoOf: 장소 목록 → 이름판 데이터', () => {
  const regions = [
    { code: 'SEOUL_SEODAEMUN', label: '서대문구', group: 'seoul', living_area: 'nw' },
    { code: 'GG_SIHEUNG', label: '시흥시', group: 'gyeonggi', living_area: null },
  ];
  it('구: 생활권 색 키, 시: 경기', () => {
    expect(placeSignInfoOf({ id: 'gu-seodaemun', kind: 'gu', region: 'SEOUL_SEODAEMUN', label: '서대문구' }, regions)).toEqual({ type: 'gu', text: '서대문구', group: 'seoul', livingArea: 'nw' });
    expect(placeSignInfoOf({ id: 'city-siheung', kind: 'city', region: 'GG_SIHEUNG', label: '시흥시' }, regions)).toEqual({ type: 'city', text: '시흥시', group: 'gyeonggi', livingArea: null });
  });
  it('서버가 sign을 주면 영문·노선·이전/다음을 그대로 쓴다', () => {
    const l = placeSignInfoOf({ id: 'stn-x', kind: 'station', region: 'SEOUL_SEODAEMUN', label: '신촌', sign: { text: '신촌', en: 'Sinchon', lines: ['2'], prev: '이대', next: '홍대입구' } } as never, regions);
    expect(l).toMatchObject({ type: 'station', en: 'Sinchon', lines: ['2'], prev: '이대', next: '홍대입구' });
  });
  it('장소 정보가 없으면 강남구 기본', () => expect(placeSignInfoOf(null, regions)).toMatchObject({ type: 'gu', text: '강남구', livingArea: 'se' }));
});

describe('보조 함수', () => {
  it('splitName: 괄호 우선, 아니면 균형', () => {
    expect(splitName('총신대입구(이수)', measure)).toEqual(['총신대입구', '(이수)']);
    expect(splitName('동대문역사문화공원', measure)).toEqual(['동대문역사', '문화공원']);
    expect(splitName('강', measure)).toBeNull();
  });
  it('wrapWords / ellipsize', () => {
    expect(wrapWords('aaa bbb ccc', 24, measure)).toEqual(['aaa', 'bbb', 'ccc']);
    expect(wrapWords('abcdefghij', 20, measure)).toBeNull();
    expect(ellipsize('동대문역사문화공원', 44, measure)).toBe('동대문…');
    expect(ellipsize('강남', 40, measure)).toBe('강남');
  });
  it('roundedRuns: 모서리는 계단, 가운데는 꽉 참', () => {
    const r = roundedRuns(10, 8, 2);
    expect(r[0]).toMatchObject({ x: 2, w: 6 });
    expect(r[1]).toMatchObject({ x: 1, w: 8 });
    expect(r[3]).toMatchObject({ x: 0, w: 10 });
    expect(r[7]).toMatchObject({ x: 2, w: 6 });
  });
  it('노선 표의 색은 #RRGGBB', () => {
    for (const s of Object.values(LINE_STYLES)) expect(s.color).toMatch(/^#[0-9A-Fa-f]{6}$/);
  });
});

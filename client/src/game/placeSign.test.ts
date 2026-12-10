import { describe, expect, it } from 'vitest';
import {
  LINE_STYLES, hanokPlaque, layoutPlaque, placeSignInfoOf, layoutPlaceSign, ellipsize, layoutAreaSign, layoutStationSign, roundedRuns, splitName, wrapWords, SIGN_W, NAME_PX, SMALL_PX,
  type DrawOp, type Measure, type PlaceSignInfo,
} from './placeSign';

/** 갈무리 근사: 한글·화살표·말줄임은 글자 크기만큼, 영문·숫자·기호는 6/12 (갈무리 12px 기준 근사) */
const measure: Measure = (t, px) => [...t].reduce((a, c) => a + (c.charCodeAt(0) > 0x7f ? px : Math.round((px * 6) / 12)), 0);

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
    expect(name.px).toBe(NAME_PX);
    const chip = texts(l).find((t) => t.text === '2')!;
    expect(chip.x).toBeGreaterThan(name.x + name.w);
    expectInside(l);
  });
  it('이름이 144에 안 들어가면 176 폭으로 넓힌다(글자는 24px 그대로)', () => {
    const l = layoutStationSign({ ...GANGNAM, text: '서울대입구역', lines: ['2'] }, measure);
    expect(l.w).toBe(176);
    expect(texts(l).find((t) => t.text === '서울대입구역')!.px).toBe(NAME_PX);
    expectInside(l);
  });
  it('최악: 동대문역사문화공원 + 영문 + 칩 3개 + +2 — 176 폭, 이름 2줄, 칩은 마지막 이름 줄 옆, 영문 2줄', () => {
    const l = layoutStationSign(DDP, measure);
    expect(l.w).toBe(176);
    const names = texts(l).filter((t) => t.px === NAME_PX);
    expect(names.map((t) => t.text).join('')).toBe('동대문역사문화공원');
    expect(names).toHaveLength(2);
    expect(texts(l).some((t) => t.text === '+2')).toBe(true);
    expect(texts(l).filter((t) => ['2', '4', '5'].includes(t.text))).toHaveLength(3);
    const en = texts(l).filter((t) => t.px === SMALL_PX && /[A-Za-z]/.test(t.text) && t.text.length > 3);
    expect(en.map((t) => t.text).join(' ')).toBe('Dongdaemun History & Culture Park');
    expectInside(l);
  });
  it('총신대입구(이수): 괄호 앞에서 두 줄', () => {
    const l = layoutStationSign(ISU, measure);
    expect(texts(l).filter((t) => t.px === NAME_PX).map((t) => t.text)).toEqual(['총신대입구', '(이수)']);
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
    expect(texts(l).filter((t) => t.w === SMALL_PX && /^[1-7]$/.test(t.text))).toHaveLength(3);
    expect(texts(l).some((t) => t.text === '+4')).toBe(true);
  });
  it('밝은 노선 색(9호선)은 짙은 테두리 칩, 어두운 색은 테두리 없음', () => {
    const l9 = layoutStationSign({ ...GANGNAM, lines: ['9'] }, measure);
    expect(l9.ops.filter((o) => o.op === 'rect' && o.color === '#2a2f3a')).toHaveLength(1);
    const l2 = layoutStationSign({ ...GANGNAM, lines: ['2'] }, measure);
    expect(l2.ops.filter((o) => o.op === 'rect' && o.color === '#2a2f3a')).toHaveLength(0);
  });
  it('높이는 내용에 따라 달라지지만 최악도 110px 안', () => {
    expect(layoutStationSign(GANGNAM, measure).h).toBeLessThan(layoutStationSign(DDP, measure).h);
    expect(layoutStationSign(DDP, measure).h).toBeLessThanOrEqual(110);
  });
  it('슬롯 높이(66) 넘으면 띠 → 영문 순으로 뺀다. 최악(동대문역사문화공원)은 띠·영문 2줄을 모두 빼야 들어간다(글자가 12px 격자로 커져 T50 이후)', () => {
    for (const info of [DDP, ISU, DMC, GANGNAM]) expect(layoutStationSign(info, measure, 66).h).toBeLessThanOrEqual(66);
    const worst = layoutStationSign(DDP, measure, 66);
    expect(texts(worst).filter((t) => t.px === NAME_PX).map((t) => t.text)).toEqual(['동대문역사', '문화공원']);
    expect(texts(worst).some((t) => /Culture/.test(t.text))).toBe(false); // 12px 격자: 한글 2줄(48)+영문 2줄이 슬롯 66을 넘어 영문도 뺌
    expect(texts(worst).some((t) => t.text.includes('←'))).toBe(false); // 띠는 뺌
    const tall = layoutStationSign(DDP, measure, 60); // 더 좁으면 영문도 뺀다
    expect(texts(tall).some((t) => /Culture/.test(t.text))).toBe(false);
    expect(texts(tall).filter((t) => t.px === NAME_PX)).toHaveLength(2);
  });
  it('슬롯이 넉넉하면 띠까지 모두 보인다', () => {
    expect(texts(layoutStationSign(GANGNAM, measure, 66)).some((t) => t.text.includes('→'))).toBe(true);
  });
});

describe('이름판 글꼴 격자 (T50)', () => {
  it("갈무리는 12px 격자: 기준 크기 12, 한글 24(2배)·작은 글씨 12 — 11px로 그리면 'ㅊ'·'ㅌ' 획이 사라진다", async () => {
    const { FONT } = await import('../assets/manifest');
    expect(FONT.basePx).toBe(12);
    expect(SMALL_PX).toBe(FONT.basePx);
    expect(NAME_PX).toBe(FONT.basePx * 2);
  });
  it('실측 최장 로마자(Yeongdeungpo-gu 12px ≈ 115)도 128 판 안쪽 폭(116)에 한 줄로 들어간다', () => {
    const real: Measure = (t, px) => (t === 'Yeongdeungpo-gu' ? Math.ceil((115 * px) / 12) : measure(t, px));
    const l = layoutAreaSign({ type: 'gu', text: '영등포구', en: 'Yeongdeungpo-gu' }, real);
    expect(texts(l).map((t) => t.text)).toEqual(['영등포구', 'Yeongdeungpo-gu']);
  });
});

describe('오피스 지구 이름판 (T65)', () => {
  it('두 줄 이름은 슬롯 높이(66)에 로마자까지 못 넣으면 로마자를 빼고 슬롯 안에 든다', () => {
    const info: PlaceSignInfo = { type: 'gu', text: '판교 테크노밸리', en: 'Pangyo Techno', group: 'gyeonggi', livingArea: null };
    const l = layoutPlaceSign(info, measure, 66);
    expect(l.h).toBeLessThanOrEqual(66);
    expect(texts(l).map((t) => t.text)).toEqual(['판교', '테크노밸리']); // 공백에서 끊는다
  });
  it('가운뎃점은 앞 줄에 남기고 끊는다', () => {
    const l = layoutPlaceSign({ type: 'gu', text: '강남·테헤란로', en: 'Teheran-ro', group: 'seoul', livingArea: 'se' }, measure, 66);
    expect(texts(l).map((t) => t.text)).toEqual(['강남·', '테헤란로']);
  });
  it('한 줄 이름은 슬롯 안에서 로마자를 그대로 둔다', () => {
    const l = layoutPlaceSign({ type: 'gu', text: '여의도', en: 'Yeouido', group: 'seoul', livingArea: 'sw' }, measure, 66);
    expect(texts(l).map((t) => t.text)).toEqual(['여의도', 'Yeouido']);
  });
});

describe('옛스러운 현판 이름판 (T68, hanok_old_town)', () => {
  const info = (text: string, plaque: 'wood' | 'ink' = 'wood'): PlaceSignInfo => ({ type: 'gu', text, en: 'X', group: 'seoul', livingArea: 'downtown', plaque });
  const rects = (l: { ops: DrawOp[] }) => l.ops.filter((o): o is Extract<DrawOp, { op: 'rect' }> => o.op === 'rect');
  it('짧은 이름은 한 줄·폭 164(안쪽 글자 폭 140) 높이 48, 글자는 24px 판자 면 안, 로마자·칩 없음', () => {
    const l = layoutPlaque(info('종로구'), measure, 'wood');
    expect(l.kind).toBe('plaque');
    expect(l.w).toBe(164);
    expect(l.h).toBe(48);
    const t = texts(l);
    expect(t.map((x) => [x.text, x.px])).toEqual([['종로구', NAME_PX]]);
    expect(t[0].x).toBeGreaterThanOrEqual(10);
    expect(t[0].x + t[0].w).toBeLessThanOrEqual(l.w - 10);
    expect(t[0].y + NAME_PX).toBeLessThanOrEqual(l.h - 4);
  });
  it('실제 장소 sign 은 현판 종류를 variant 로 정한다: 변형 2만 먹빛·금, 나머지 나무', () => {
    expect([0, 1, 2, undefined].map(hanokPlaque)).toEqual(['wood', 'wood', 'ink', 'wood']);
    const regions = [{ code: 'SEOUL_JONGNO', label: '종로구', group: 'seoul', living_area: 'downtown' }];
    const place = (variant: number, template = 'hanok_old_town') => ({ id: 'office-gwanghwamun', kind: 'office', region: 'SEOUL_JONGNO', label: '광화문·종로', template, variant, sign: { type: 'gu', text: '광화문·종로', en: 'Gwanghwamun' } });
    expect(placeSignInfoOf(place(0), regions).plaque).toBe('wood');
    expect(placeSignInfoOf(place(2), regions).plaque).toBe('ink');
    expect(placeSignInfoOf(place(0, 'station_cross'), regions).plaque).toBeUndefined(); // 다른 템플릿은 파란 표지판 그대로
    expect(layoutPlaceSign(placeSignInfoOf(place(0), regions), measure, 66).kind).toBe('plaque');
    expect(layoutPlaceSign(placeSignInfoOf(place(0, 'station_cross'), regions), measure, 66).kind).toBe('area');
  });
  it('현판 2종은 색만 다르다: 나무(갈색 판·크림 글씨) / 먹빛·금', () => {
    const wood = layoutPlaque(info('종로'), measure, 'wood'), ink = layoutPlaque(info('종로', 'ink'), measure, 'ink');
    expect(wood.ops.length).toBe(ink.ops.length);
    expect(texts(wood)[0].color).toBe('#fcf0d0');
    expect(texts(ink)[0].color).toBe('#f4cc60');
    expect(rects(wood).some((r) => r.color === '#a87446')).toBe(true);
    expect(rects(ink).some((r) => r.color === '#242022')).toBe(true);
  });
  it('최악 값: 오피스 지구 이름 전부(7글자 두 줄 포함)가 슬롯(176x66) 안에 들고 글자는 줄이지 않는다', () => {
    const names = ['강남·테헤란로', '여의도', '광화문·종로', '을지로', '판교 테크노밸리', '가산 디지털단지', '구로 디지털단지', '성수', '마곡', '상암DMC', '용산', '삼성동', '잠실', '서초·교대', '수원 영통', '용인 기흥'];
    for (const style of ['wood', 'ink'] as const) {
      for (const n of names) {
        const l = layoutPlaque(info(n, style), measure, style);
        expect(l.w, n).toBeLessThanOrEqual(176);
        expect(l.h, n).toBeLessThanOrEqual(66);
        for (const t of texts(l)) {
          expect(t.px, n).toBe(NAME_PX);
          expect(t.x, n).toBeGreaterThanOrEqual(10);
          expect(t.x + t.w, n).toBeLessThanOrEqual(l.w - 10);
          expect(t.y + NAME_PX, n).toBeLessThanOrEqual(l.h - 4);
        }
        for (const o of l.ops) {
          expect(o.x, n).toBeGreaterThanOrEqual(0);
          expect(o.y, n).toBeGreaterThanOrEqual(0);
          expect(o.x + o.w, n).toBeLessThanOrEqual(l.w);
          if (o.op !== 'text') expect(o.y + o.h, n).toBeLessThanOrEqual(l.h);
        }
        expect(texts(l).map((t) => t.text).join('').replace(/[ ·]/g, ''), n).toBe(n.replace(/[ ·]/g, ''));
      }
    }
    // 두 줄 이름은 공백·가운뎃점에서 끊는다
    expect(texts(layoutPlaque(info('판교 테크노밸리'), measure, 'wood')).map((t) => t.text)).toEqual(['판교', '테크노밸리']);
    expect(texts(layoutPlaque(info('강남·테헤란로'), measure, 'ink')).map((t) => t.text)).toEqual(['강남·', '테헤란로']);
    expect(layoutPlaque(info('판교 테크노밸리'), measure, 'wood').h).toBe(65);
    // 광화문·종로(5글자+가운뎃점)는 가운뎃점을 12px 로 재는 실제 폰트에서 한 줄이다(여기 measure 는 24px 로 재 176 폭 한 줄)
    const gwang = layoutPlaque(info('광화문·종로'), measure, 'wood');
    expect(texts(gwang)).toHaveLength(1);
    expect(gwang.h).toBe(48);
  });
});

describe('구·시 파란 도로 표지판 레이아웃 (ADR-103)', () => {
  const gu = (text: string, en: string): PlaceSignInfo => ({ type: 'gu', text, en, livingArea: 'se', group: 'seoul' });
  const city = (text: string, en: string): PlaceSignInfo => ({ type: 'city', text, en, livingArea: null, group: 'gyeonggi' });
  const REGIONS: [PlaceSignInfo][] = [
    [gu('영등포구', 'Yeongdeungpo-gu')], [gu('서대문구', 'Seodaemun-gu')], [gu('동대문구', 'Dongdaemun-gu')], [gu('중구', 'Jung-gu')],
    [city('광명시', 'Gwangmyeong-si')], [city('시흥시', 'Siheung-si')],
  ];
  it('폭은 항상 128, 한글 24px 위 + 로마자 12px 아래, 보조 문구(서울특별시·경기도)는 없다', () => {
    for (const [info] of REGIONS) {
      const l = layoutAreaSign(info, measure);
      expect(l.w).toBe(SIGN_W);
      const t = texts(l);
      expect(t.find((x) => x.text === info.text)!.px).toBe(NAME_PX);
      expect(t.find((x) => x.text === info.en)!.px).toBe(SMALL_PX);
      expect(t.some((x) => x.text === '서울특별시' || x.text === '경기도')).toBe(false);
      const [han, rom] = [t.find((x) => x.text === info.text)!, t.find((x) => x.text === info.en)!];
      expect(rom.y).toBeGreaterThanOrEqual(han.y + NAME_PX); // 겹치지 않는다
    }
  });
  it('글자는 판 안쪽(흰 테두리 밖)에 들어가고 정수 좌표다 — 가장 긴 지역으로', () => {
    for (const [info] of REGIONS) {
      const l = layoutAreaSign(info, measure);
      for (const o of texts(l)) {
        expect(o.x).toBeGreaterThanOrEqual(6);
        expect(o.x + o.w).toBeLessThanOrEqual(SIGN_W - 6);
        expect(Number.isInteger(o.x) && Number.isInteger(o.y)).toBe(true);
      }
    }
  });
  it('흰 글씨·파란 면·흰 테두리(실제 기관 색·로고 없음)', () => {
    const l = layoutAreaSign(REGIONS[0][0], measure);
    const plates = l.ops.filter((o): o is Extract<DrawOp, { op: 'plate' }> => o.op === 'plate');
    expect(plates[0].fill).toBe('#f3f6fb');
    expect(plates[1].fill).toBe('#1559b5');
    expect(texts(l).every((x) => ['#ffffff', '#d6e6ff'].includes(x.color))).toBe(true);
  });
  it('외벽에 걸린 판: 기둥 없이 판 면만 슬롯 높이(66) 안에 들어간다', () => {
    const l = layoutAreaSign(REGIONS[0][0], measure);
    expect(SIGN_W).toBeLessThanOrEqual(176); // 슬롯 폭
    const bottom = Math.max(...l.ops.map((o) => (o.op === 'text' ? o.y + o.px : o.y + o.h)));
    expect(bottom).toBe(l.h);
    expect(l.h).toBeLessThanOrEqual(66); // 슬롯 높이
  });
  it('밤 반사(lit)는 더 밝은 면만', () => {
    const day = layoutAreaSign(REGIONS[0][0], measure);
    const lit = layoutAreaSign(REGIONS[0][0], measure, true);
    expect(lit.h).toBe(day.h);
    expect(lit.ops.length).toBeLessThanOrEqual(day.ops.length);
    const f = (l: typeof day) => parseInt((l.ops.filter((o) => o.op === 'plate')[1] as Extract<DrawOp, { op: 'plate' }>).fill.slice(1), 16);
    expect(f(lit)).toBeGreaterThan(f(day));
  });
  it('로마자가 없으면 한글만, 너무 길면 로마자 줄만 뺀다(한글은 줄이지 않는다)', () => {
    const noEn = layoutAreaSign({ type: 'gu', text: '강남구', group: 'seoul', livingArea: 'se' }, measure);
    expect(texts(noEn)).toHaveLength(1);
    const long = layoutAreaSign(gu('강남구', 'Abcdefghijklmnopqrstuvwxyz-gu'), measure);
    expect(texts(long).map((x) => x.px)).toEqual([NAME_PX]);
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
  it('서버 역 sign(name·roman·lines[{id}]·main_line)을 역 이름판 데이터로 바꾼다', () => {
    const info = placeSignInfoOf({
      id: 'stn-yeoksam', kind: 'station', region: 'SEOUL_SEODAEMUN', label: '역삼',
      sign: { type: 'station', name: '역삼', roman: 'Yeoksam', lines: [{ id: '3', label: '3' }, { id: '2', label: '2' }], main_line: '2', number: '221', prev: '강남', next: '선릉' },
    }, regions);
    expect(info).toMatchObject({ type: 'station', text: '역삼', en: 'Yeoksam', lines: ['2', '3'], prev: '강남', next: '선릉' });
    const l = layoutPlaceSign(info, measure, 66); // 예전엔 노선 객체 때문에 여기서 던져 이전 판이 남았다
    expect(l.kind).toBe('station');
    expect(texts(l).some((x) => x.text === '역삼')).toBe(true);
  });
  it('구·시 sign(text·en)은 파란 표지판 데이터, 구↔역 어느 쪽 순서로 바꿔도 장소 값만 따른다', () => {
    const gu = { id: 'gu-seodaemun', kind: 'gu', region: 'SEOUL_SEODAEMUN', label: '서대문구', sign: { type: 'gu', text: '서대문구', en: 'Seodaemun-gu' } };
    const stn = { id: 'stn-x', kind: 'station', region: 'SEOUL_SEODAEMUN', label: '신촌', sign: { type: 'station', name: '신촌', roman: 'Sinchon', lines: [{ id: '2', label: '2' }], main_line: '2' } };
    const seq = [gu, stn, gu].map((p) => layoutPlaceSign(placeSignInfoOf(p, regions), measure, 66).kind);
    expect(seq).toEqual(['area', 'station', 'area']);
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
    expect(ellipsize('동대문역사문화공원', 48, measure)).toBe('동대문…');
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

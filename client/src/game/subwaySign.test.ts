import { describe, expect, it } from 'vitest';
import stationsRaw from '../../../server/app/regions/stations.json?raw';
import { LINE_STYLES, placeSignInfoOf, type DrawOp, type Measure, type PlaceSignInfo } from './placeSign';
import { BOARD_MAX_H, BOARD_W, PILL_H, PILL_W, PLATE_W, layoutSubwayBoard, layoutSubwayPlate, stubLines, wrapName } from './subwaySign';

/** 갈무리 12px 실측에 가깝게 보수적으로: 한글·기호는 글자 크기, 영문·숫자·'.'는 0.64em(올림, R17 실측 약 0.64em) */
const measure: Measure = (t, px) => [...t].reduce((a, c) => a + (c.charCodeAt(0) > 0x7f ? px : Math.ceil(px * 0.64)), 0);

interface Station { id: string; label: string; region: string; sign: Record<string, unknown>; aliases: string[] }
const stations: Station[] = JSON.parse(stationsRaw).stations;
const regions = [...new Set(stations.map((s) => s.region))].map((code) => ({ code, label: code, group: 'seoul', living_area: 'se' }));
const infoOf = (s: Station): PlaceSignInfo => placeSignInfoOf({ id: s.id, kind: 'station', region: s.region, label: s.label, template: 'subway_platform', variant: 0, sign: s.sign } as never, regions);
const byName = (n: string): Station => stations.find((s) => s.label === n)!;
const texts = (ops: DrawOp[]) => ops.filter((o): o is Extract<DrawOp, { op: 'text' }> => o.op === 'text');

describe('placeSignInfoOf: 지하철역 장소', () => {
  it('template 이 subway_platform 이면 승강장 판(subway)과 역 번호를 담는다. 다른 템플릿 역은 그대로', () => {
    const info = infoOf(byName('역삼'));
    expect(info).toMatchObject({ type: 'station', text: '역삼', en: 'Yeoksam', lines: ['2'], number: '221', prev: '강남', next: '선릉', subway: true });
    const old = placeSignInfoOf({ id: 'stn-x', kind: 'station', region: 'R', label: '역삼', template: 'station_cross', sign: byName('역삼').sign } as never, regions);
    expect(old.subway).toBeUndefined();
    expect(placeSignInfoOf({ id: 'gu-x', kind: 'gu', region: 'R', label: '강남구', template: 'subway_platform' } as never, regions).subway).toBeUndefined();
  });
});

describe('승강장 역명판 (R17 §17.6 규칙, ADR-123)', () => {
  const plates = stations.map((s) => ({ s, l: layoutSubwayPlate(infoOf(s), measure) }));

  it('424곳(서울 307 + 경기 117) 모두 이름이 잘리지 않고(…없음) 이름 영역 안에 들어가며 판 크기는 244x50', () => {
    expect(plates).toHaveLength(424);
    for (const { s, l } of plates) {
      expect(l.nameLines.join(''), s.label).toBe(s.label);
      expect(l.nameLines.length, s.label).toBeLessThanOrEqual(2);
      const px = l.tier === 'T1' ? 24 : 12;
      for (const t of l.nameLines) expect(measure(t, px), `${s.label} ${t}`).toBeLessThanOrEqual(l.area);
      expect([l.w, l.h]).toEqual([PLATE_W, PILL_H]);
    }
  });

  it('모든 그리기 명령이 판 안(244x50)에 있고 글자는 정수 좌표', () => {
    for (const { s, l } of plates) {
      for (const o of l.ops) {
        const w = o.op === 'text' ? o.w : o.w, h = o.op === 'text' ? o.px : o.h;
        expect(o.x, s.label).toBeGreaterThanOrEqual(0);
        expect(o.y, s.label).toBeGreaterThanOrEqual(0);
        expect(o.x + w, `${s.label} ${JSON.stringify(o)}`).toBeLessThanOrEqual(PLATE_W);
        expect(o.y + h, `${s.label} ${JSON.stringify(o)}`).toBeLessThanOrEqual(PILL_H + 1);
        expect(Number.isInteger(o.x) && Number.isInteger(o.y)).toBe(true);
      }
    }
  });

  it('단계: 대부분 24px 한 줄, 긴 이름은 12px 한 줄, 가장 긴 것만 12px 두 줄', () => {
    const tier = (n: string) => layoutSubwayPlate(infoOf(byName(n)), measure);
    expect(tier('역삼').tier).toBe('T1');
    expect(tier('동대문역사문화공원')).toMatchObject({ tier: 'T2b', nameLines: ['동대문역사', '문화공원'] });
    for (const n of ['서울지방병무청', '4.19민주묘지', '디지털미디어시티', '가산디지털단지', '서울대벤처타운', '고속터미널', '김포공항']) {
      expect(tier(n).tier, n).toBe('T2a');
      expect(texts(tier(n).ops).find((t) => t.text === n)?.px, n).toBe(12);
    }
    const count = (t: string) => plates.filter((p) => p.l.tier === t).length;
    expect(count('T1')).toBeGreaterThan(255);
    expect(count('T2b')).toBeLessThanOrEqual(2);
    expect(count('T1') + count('T2a') + count('T2b')).toBe(424);
  });

  it('영문은 12px 한 줄, 길면 단어 단위로 자르고 …, 한글 이름·칩은 항상 남는다', () => {
    const l = layoutSubwayPlate(infoOf(byName('서울지방병무청')), measure);
    expect(l.englishCut).toBe(true);
    expect(l.english!.endsWith('…')).toBe(true);
    expect(l.english!.length).toBeGreaterThan(2);
    expect(texts(l.ops).find((t) => t.text === l.english)?.px).toBe(12);
    const ddp = layoutSubwayPlate(infoOf(byName('동대문역사문화공원')), measure);
    expect(ddp.english!.endsWith('…')).toBe(true);
    expect(layoutSubwayPlate(infoOf(byName('역삼')), measure).englishCut).toBe(false);
    for (const { s, l: p } of plates) expect(p.english, s.label).toBeTruthy(); // 영문이 빠지는 역은 없다
  });

  it('번호 원: 번호가 있으면 번호, 없는 116곳(서울 41 + 경기 75)은 노선 약칭(원을 생략하지 않는다)', () => {
    const noNumber = stations.filter((s) => !s.sign.number);
    expect(noNumber).toHaveLength(116);
    expect(layoutSubwayPlate(infoOf(byName('역삼')), measure).circleText).toBe('221');
    const lineLabel = (s: Station) => LINE_STYLES[s.sign.main_line as string].label; // 약칭: 1~9 숫자, 신·수·경·공·우·림…
    for (const s of noNumber) {
      const l = layoutSubwayPlate(infoOf(s), measure);
      expect(l.circleText, s.label).toBe(lineLabel(s));
      expect(texts(l.ops).some((t) => t.text === l.circleText && t.x < 40 + 3 + 3 + 26), s.label).toBe(true); // 원 안에 그린다
    }
    for (const s of stations.filter((q) => q.sign.number)) expect(layoutSubwayPlate(infoOf(s), measure).circleText, s.label).toBe(s.sign.number);
  });

  it('환승 칩: 대표 노선은 번호 원이고 나머지가 칩(노선 2개면 1열, 3개 이상이면 2열)', () => {
    const chips = (n: string) => layoutSubwayPlate(infoOf(byName(n)), measure).chipLabels;
    expect(chips('역삼')).toEqual([]);
    expect(chips('강남')).toEqual(['신']);
    expect(chips('사당')).toEqual(['4']);
    expect(chips('김포공항')).toHaveLength(4);
    for (const { s, l } of plates) expect(l.chipLabels.length, s.label).toBe((s.sign.lines as unknown[]).length - 1);
  });

  it('양옆 띠: 이전·다음 역이 없는 종점은 그쪽 띠가 없고, 있으면 노선색 띠 + 화살표', () => {
    const arrows = (n: string) => texts(layoutSubwayPlate(infoOf(byName(n)), measure).ops).filter((t) => t.text === '←' || t.text === '→').map((t) => t.text);
    expect(arrows('역삼')).toEqual(['←', '→']);
    expect(arrows('개화')).toEqual(['→']);
    expect(arrows('마천')).toEqual(['←']);
    expect(stubLines('강남', measure)).toEqual({ lines: ['강남'], cut: false });
    const long = stubLines('월드컵경기장', measure);
    expect(long.lines.length).toBeLessThanOrEqual(2);
  });

  it('알약 본체 + 띠는 슬롯 폭 안: 판 폭 244 = 알약 164 + 40x2', () => {
    expect(PILL_W + 80).toBe(PLATE_W);
    expect(PLATE_W).toBeLessThanOrEqual(248); // map place_sign 슬롯 폭
  });
});

describe('경기 12시 역 최악 값 (R19): 서울과 합친 424곳 전체에서 잘림이 없다', () => {
  const gg = stations.filter((s) => s.region.startsWith('GG_'));
  const longest = (key: (s: Station) => number) => gg.reduce((a, b) => (key(b) > key(a) ? b : a));
  it('경기 117곳, 가장 긴 한글 이름·영문·번호는 판 안에 들어간다', () => {
    expect(gg).toHaveLength(117);
    const ko = longest((s) => [...s.label].length);
    expect(ko.label).toBe('부천종합운동장');
    const en = longest((s) => String(s.sign.roman).length);
    expect(en.sign.roman).toBe('Yongin City Hall·Yongin Univ.');
    for (const s of [ko, en, byName('정부과천청사'), byName('전대·에버랜드'), byName('용인중앙시장'), byName('한대앞'), byName('남한산성입구')]) {
      const p = layoutSubwayPlate(infoOf(s), measure), b = layoutSubwayBoard(infoOf(s), measure);
      expect(p.nameLines.join(''), s.label).toBe(s.label);
      expect(b.nameLines.join(''), s.label).toBe(s.label);
      expect(p.english, s.label).toBeTruthy();
      expect(p.english!.length, s.label).toBeGreaterThan(2); // 영문은 길면 단어 단위로 …(첫 단어는 남는다)
    }
  });
  it('번호 글자가 가장 긴 에버라인(Y1xx)·신분당(Dxx)도 이름 영역이 모자라지 않고, 번호 없는 역은 노선 칩만', () => {
    const ever = byName('전대·에버랜드');
    expect(layoutSubwayPlate(infoOf(ever), measure).circleText).toBe('Y124');
    expect(layoutSubwayPlate(infoOf(byName('송내')), measure).circleText).toBe('1');
    expect(layoutSubwayPlate(infoOf(byName('용인중앙시장')), measure).tier).not.toBe('T2b');
    expect(layoutSubwayPlate(infoOf(byName('수원')), measure).chipLabels).toEqual(['수']);
    expect(layoutSubwayPlate(infoOf(byName('초지')), measure).chipLabels).toEqual(['수', '서']);
    expect(layoutSubwayPlate(infoOf(byName('판교')), measure).chipLabels).toEqual(['강']);
    expect(layoutSubwayPlate(infoOf(byName('동백')), measure).chipLabels).toEqual([]);
    for (const s of gg) for (const k of s.sign.lines as { id: string }[]) expect(LINE_STYLES[k.id], `${s.label} ${k.id}`).toBeTruthy();
  });
  it('이음매: 사당 ↔ 남태령 ↔ 선바위 (서울-경기 이웃 이름이 그대로 띠에 쓰인다)', () => {
    expect(infoOf(byName('남태령'))).toMatchObject({ prev: '사당', next: '선바위' });
    expect(infoOf(byName('선바위'))).toMatchObject({ prev: '남태령', next: '경마공원' });
  });
});

describe('출입구 안내판 (ADR-122): 424곳 모두 이름이 잘리지 않는다', () => {
  const boards = stations.map((s) => ({ s, l: layoutSubwayBoard(infoOf(s), measure) }));

  it('이름 줄을 이으면 원래 이름, 줄 수 최대 3, 한 줄 폭 한도 안, …가 없다', () => {
    for (const { s, l } of boards) {
      expect(l.nameLines.join(''), s.label).toBe(s.label);
      expect(l.nameLines.join('')).not.toContain('…');
      expect(l.nameLines.length, s.label).toBeLessThanOrEqual(3);
      for (const t of l.nameLines) expect(measure(t, 12), `${s.label} ${t}`).toBeLessThanOrEqual(42);
      expect(texts(l.ops).filter((t) => l.nameLines.includes(t.text)).map((t) => t.text)).toEqual(l.nameLines);
    }
  });

  it('판은 48폭이고 높이는 슬롯(96) 안, 모든 명령이 판 안', () => {
    for (const { s, l } of boards) {
      expect(l.w).toBe(BOARD_W);
      expect(l.h, s.label).toBeLessThanOrEqual(BOARD_MAX_H);
      for (const o of l.ops) {
        const w = o.w, h = o.op === 'text' ? o.px : o.h;
        expect(o.x, s.label).toBeGreaterThanOrEqual(0);
        expect(o.x + w, `${s.label} ${JSON.stringify(o)}`).toBeLessThanOrEqual(BOARD_W);
        expect(o.y + h, `${s.label} ${JSON.stringify(o)}`).toBeLessThanOrEqual(l.h);
      }
    }
  });

  it('노선 원이 노선 수만큼(대표 노선 맨 앞), 3개씩 줄을 바꾼다', () => {
    const dots = (n: string) => layoutSubwayBoard(infoOf(byName(n)), measure);
    expect(dots('역삼').dotRows).toBe(1);
    expect(dots('김포공항').dotRows).toBe(2);
    const circles = (n: string) => dots(n).ops.filter((o) => o.op === 'rrect' && o.w === 13 && o.h === 13 && o.r === 6).length;
    expect(circles('역삼')).toBe(1 + 1); // 노선 원 1 + 출입구 번호 원 1
    expect(circles('김포공항')).toBe(5 + 1);
  });

  it('최악 값: 동대문역사문화공원은 3줄, 가장 큰 판도 96 이하', () => {
    expect(layoutSubwayBoard(infoOf(byName('동대문역사문화공원')), measure).nameLines).toEqual(['동대문', '역사문', '화공원']);
    expect(Math.max(...boards.map((b) => b.l.h))).toBeLessThanOrEqual(BOARD_MAX_H);
  });

  it('wrapName: 줄 수가 같으면 줄 폭이 고르다', () => {
    expect(wrapName('김포공항', measure)).toEqual(['김포', '공항']);
    expect(wrapName('강남', measure)).toEqual(['강남']);
    expect(wrapName('서울대입구', measure)).toEqual(['서울대', '입구']);
  });
});

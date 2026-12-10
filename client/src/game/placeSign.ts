/**
 * 장소 이름판 레이아웃 (R7, ADR-086·087, docs/10-regions.md §4.3).
 * 입력 = 장소의 sign 데이터, 출력 = 판 크기와 그리기 명령(사각형·글자) 목록. 글자 너비는 측정 함수를 주입받아
 * 폰트 없이도(vitest) 계산·검증할 수 있다. 실제로 캔버스에 칠하는 일은 placeSignDraw.ts가 한다.
 *
 * 규칙 요약
 *  - 한글 이름은 항상 12px × 2(=24px). 넘쳐도 글자를 줄이지 않고 폭 단계(144 → 176) → 이름 2줄 → 칩 줄 분리 순으로 푼다.
 *  - 영문은 12px(갈무리 기준 크기)로 판 폭에 맞춰 최대 2줄까지 줄바꿈, 그래도 안 들어가면 영문 줄을 생략한다.
 *  - 모든 좌표는 정수 픽셀. 판 크기는 내용에 따라 정해지고, 장면에서는 슬롯 아래 가운데에 붙는다.
 *  - 실제 역 표지의 판 색·서체·로고와 구청 CI 색은 쓰지 않는다.
 */

import { areaKeyOf } from '../ui/regionPalette';
import type { PlaceInfo, RegionInfo } from '../net/places';

export type Measure = (text: string, px: number) => number;

export type PlaqueStyle = 'wood' | 'ink';

export type LivingArea = 'downtown' | 'ne' | 'nw' | 'sw' | 'se';

/** 장소의 sign 데이터(regions.json `sign` + 지역 정보). 노선은 LINE_STYLES의 키 목록, 대표 노선이 맨 앞 */
export interface PlaceSignInfo {
  type: 'station' | 'gu' | 'city';
  text: string;
  en?: string;
  lines?: string[];
  prev?: string;
  next?: string;
  /** 구 표지 색(서울 생활권). 경기 시는 null */
  livingArea?: LivingArea | null;
  group?: 'seoul' | 'gyeonggi';
  /** 역 표지 번호(예 '221'). 없는 역(코레일 선로 일련번호만 있던 41곳)은 판이 노선 약칭을 대신 쓴다 */
  number?: string;
  /** 지하 승강장(subway_platform) 장소: 역명판을 승강장 알약 모양(layoutSubwayPlate)으로 그린다. 사거리 맵 역 판과 구·시 판은 그대로 */
  subway?: boolean;
  /** 옛스러운 현판 이름판(hanok_old_town, T68): wood 기와 지붕 달린 나무 현판 / ink 먹빛 바탕·금 글씨 현판. 있으면 type 과 상관없이 현판 한 가지로 그린다(로마자·칩 없음) */
  plaque?: PlaqueStyle;
}

/** 장소 정보가 없을 때(옛 서버·옛 링크)의 기본 판: 강남구 (ADR-085 호환) */
export const DEFAULT_PLACE_SIGN: PlaceSignInfo = { type: 'gu', text: '강남구', en: 'Gangnam-gu', group: 'seoul', livingArea: 'se' };

export const NAME_PX = 24; // 한글 이름: 갈무리 12px의 2배
export const SMALL_PX = 12; // 영문·작은 글씨·칩 글자: 갈무리 기준 크기(12px 격자)
export const STATION_STEPS = [144, 176] as const;
export const EN_LINE = 13; // 영문 줄 간격: 12px 글자 + 내림 글자(g, y) 1px
export const CHIP = 14; // 노선 칩 한 변(글자 12px + 둘레 1px)
export const MAX_CHIPS = 3;

const BORDER = 2;
const PAD_X = 4;
const PAD_Y = 3;
const GAP = 4; // 이름과 칩 사이
const CHIP_GAP = 2;
const BAND_H = 13;

/** 노선 칩 표. 색은 지도 앱들이 길 안내에 쓰는 공용 색 — **운영 기관 공식 표기와 대조 필요**(ADR-086). */
export const LINE_STYLES: Record<string, { label: string; color: string }> = {
  '1': { label: '1', color: '#0052A4' },
  '2': { label: '2', color: '#00A84D' },
  '3': { label: '3', color: '#EF7C1C' },
  '4': { label: '4', color: '#00A5DE' },
  '5': { label: '5', color: '#996CAC' },
  '6': { label: '6', color: '#CD7C2F' },
  '7': { label: '7', color: '#747F00' },
  '8': { label: '8', color: '#E6186C' },
  '9': { label: '9', color: '#BDB092' },
  신분당: { label: '신', color: '#D4003B' },
  수인분당: { label: '수', color: '#F5A200' },
  경의중앙: { label: '경', color: '#77C4A3' },
  공항철도: { label: '공', color: '#0090D2' },
  경춘: { label: '춘', color: '#0C8E72' },
  경강: { label: '강', color: '#003DA5' },
  서해: { label: '서', color: '#81A914' },
  신림: { label: '림', color: '#6789CA' },
  우이신설: { label: '우', color: '#B0CE18' },
  의정부: { label: '의', color: '#FDA600' },
  용인에버라인: { label: '용', color: '#509F22' },
  김포골드: { label: '김', color: '#A17800' },
  인천1: { label: '인', color: '#7CA8D5' },
  'GTX-A': { label: 'A', color: '#9A6292' },
};
const UNKNOWN_LINE = '#7a8190';

const STATION = { border: '#3b414d', fill: '#f7f8fa', ink: '#2a2f3a', sub: '#5a6272', band: '#dde1e8', chipEdge: '#2a2f3a', plus: '#5a6272' };

export type DrawOp =
  | { op: 'plate'; x: number; y: number; w: number; h: number; border: string; fill: string; edge: number; corner: number }
  | { op: 'rect'; x: number; y: number; w: number; h: number; color: string }
  /** 반지름 r(px)로 둥글게 깎은 사각형(승강장 역명판·번호 원·안내판 노선 원) */
  | { op: 'rrect'; x: number; y: number; w: number; h: number; r: number; color: string }
  | { op: 'text'; x: number; y: number; w: number; px: number; text: string; color: string };

export interface SignLayout {
  kind: 'station' | 'area' | 'subway' | 'board' | 'plaque';
  w: number;
  h: number;
  ops: DrawOp[];
}

export const hexLuma = (hex: string): number => {
  const n = parseInt(hex.slice(1), 16);
  return (0.299 * ((n >> 16) & 255) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
};

export const mixHex = (a: string, b: string, t: number): string => {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = (s: number) => Math.round(((pa >> s) & 255) * (1 - t) + ((pb >> s) & 255) * t);
  return `#${[16, 8, 0].map((s) => ch(s).toString(16).padStart(2, '0')).join('')}`;
};

export interface ChipSpec { label: string; color: string; light: boolean }

/** 노선 키 목록 → 보여 줄 칩(최대 3) + 남은 개수 */
export function chipsFor(lines: readonly string[] | undefined): { chips: ChipSpec[]; more: number } {
  const all = lines ?? [];
  const chips = all.slice(0, MAX_CHIPS).map((k) => {
    const s = LINE_STYLES[k] ?? { label: k.slice(0, 1) || '?', color: UNKNOWN_LINE };
    return { label: s.label, color: s.color, light: hexLuma(s.color) > 0.62 };
  });
  return { chips, more: Math.max(0, all.length - MAX_CHIPS) };
}

/** 이름을 두 줄로: 가장 넓은 줄이 가장 좁아지는 자리에서 자른다('('가 있으면 그 앞에서 우선) */
export function splitName(text: string, measure: Measure, px = NAME_PX): [string, string] | null {
  const chars = [...text];
  if (chars.length < 2) return null;
  const paren = chars.indexOf('(');
  if (paren > 0) return [chars.slice(0, paren).join(''), chars.slice(paren).join('')];
  let best: [string, string] | null = null;
  let bestW = Infinity;
  for (let i = 1; i < chars.length; i++) {
    const a = chars.slice(0, i).join(''), b = chars.slice(i).join('');
    const w = Math.max(measure(a, px), measure(b, px));
    if (w <= bestW) { bestW = w; best = [a, b]; } // 같으면 윗줄을 더 길게
  }
  return best;
}

/** 단어 단위 줄바꿈. 한 단어가 폭보다 길면 null */
export function wrapWords(text: string, maxW: number, measure: Measure, px = SMALL_PX): string[] | null {
  const words = text.split(/\s+/).filter(Boolean);
  const lines: string[] = [];
  let cur = '';
  for (const w of words) {
    if (measure(w, px) > maxW) return null;
    const t = cur ? `${cur} ${w}` : w;
    if (measure(t, px) <= maxW) cur = t;
    else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  return lines;
}

/** 폭을 넘는 글자는 끝을 '…'로 줄인다(이전·다음 역 띠 전용) */
export function ellipsize(text: string, maxW: number, measure: Measure, px = SMALL_PX): string {
  if (measure(text, px) <= maxW) return text;
  const chars = [...text];
  while (chars.length > 1 && measure(`${chars.join('')}…`, px) > maxW) chars.pop();
  return `${chars.join('')}…`;
}

const chipsWidth = (n: number, more: number, measure: Measure): number =>
  n === 0 ? 0 : n * CHIP + (n - 1) * CHIP_GAP + (more > 0 ? CHIP_GAP + measure(`+${more}`, SMALL_PX) : 0);

interface NamePlan { lines: string[]; chipsInline: boolean; step: number }

function planName(text: string, cw: number, measure: Measure): NamePlan | null {
  const withChips = cw > 0 ? GAP + cw : 0;
  const inner = (s: number) => s - 2 * (BORDER + PAD_X);
  const one = measure(text, NAME_PX);
  for (const s of STATION_STEPS) if (one + withChips <= inner(s)) return { lines: [text], chipsInline: true, step: s };
  const two = splitName(text, measure);
  if (two) {
    for (const s of STATION_STEPS) {
      if (measure(two[0], NAME_PX) <= inner(s) && measure(two[1], NAME_PX) + withChips <= inner(s)) return { lines: two, chipsInline: true, step: s };
    }
    // 칩이 이름 줄에 안 들어가면 칩만 아랫줄로
    const wide = STATION_STEPS[STATION_STEPS.length - 1];
    if (measure(two[0], NAME_PX) <= inner(wide) && measure(two[1], NAME_PX) <= inner(wide) && cw <= inner(wide)) return { lines: two, chipsInline: false, step: wide };
  }
  return null;
}

interface StationParts { band: boolean; en: boolean }

function stationLayout(info: PlaceSignInfo, measure: Measure, parts: StationParts): SignLayout {
  const { chips, more } = chipsFor(info.lines);
  const cw = chipsWidth(chips.length, more, measure);
  // 어떤 규칙으로도 이름이 안 들어가면(비정상 데이터) 가장 넓은 판에 두 줄로 두고 칩은 아랫줄
  const plan = planName(info.text, cw, measure) ?? {
    lines: splitName(info.text, measure) ?? [info.text], chipsInline: false, step: STATION_STEPS[STATION_STEPS.length - 1],
  };
  const w = plan.step;
  const inner = w - 2 * (BORDER + PAD_X);
  const left = BORDER + PAD_X;
  const ops: DrawOp[] = [];
  let y = BORDER + PAD_Y;

  const chipOps = (x: number, cy: number): DrawOp[] => {
    const out: DrawOp[] = [];
    let cx = x;
    for (const c of chips) {
      if (c.light) out.push({ op: 'rect', x: cx, y: cy, w: CHIP, h: CHIP, color: STATION.chipEdge }, { op: 'rect', x: cx + 1, y: cy + 1, w: CHIP - 2, h: CHIP - 2, color: c.color });
      else out.push({ op: 'rect', x: cx + 1, y: cy, w: CHIP - 2, h: CHIP, color: c.color }, { op: 'rect', x: cx, y: cy + 1, w: CHIP, h: CHIP - 2, color: c.color });
      out.push({ op: 'text', x: cx + 1, y: cy + 1, w: SMALL_PX, px: SMALL_PX, text: c.label, color: c.light ? STATION.ink : '#ffffff' });
      cx += CHIP + CHIP_GAP;
    }
    if (more > 0) out.push({ op: 'text', x: cx, y: cy + 1, w: measure(`+${more}`, SMALL_PX), px: SMALL_PX, text: `+${more}`, color: STATION.plus });
    return out;
  };

  plan.lines.forEach((line, i) => {
    const last = i === plan.lines.length - 1;
    const lw = measure(line, NAME_PX);
    const group = last && plan.chipsInline && cw > 0 ? lw + GAP + cw : lw;
    const gx = left + Math.floor((inner - group) / 2);
    ops.push({ op: 'text', x: gx, y, w: lw, px: NAME_PX, text: line, color: STATION.ink });
    if (last && plan.chipsInline && cw > 0) ops.push(...chipOps(gx + lw + GAP, y + Math.floor((NAME_PX - CHIP) / 2)));
    y += NAME_PX;
  });
  if (!plan.chipsInline && cw > 0) {
    y += 2;
    ops.push(...chipOps(left + Math.floor((inner - cw) / 2), y));
    y += CHIP;
  }

  if (info.en && parts.en) {
    const lines = wrapWords(info.en, inner, measure);
    if (lines && lines.length <= 2) {
      y += 2;
      for (const t of lines) {
        const tw = measure(t, SMALL_PX);
        ops.push({ op: 'text', x: left + Math.floor((inner - tw) / 2), y, w: tw, px: SMALL_PX, text: t, color: STATION.sub });
        y += EN_LINE;
      }
    }
  }

  if (parts.band && (info.prev || info.next)) {
    y += 3;
    ops.push({ op: 'rect', x: left, y, w: inner, h: BAND_H, color: STATION.band });
    const room = inner - 4; // 띠 안 좌우 2px 여백
    const mw = (t: string) => measure(t, SMALL_PX);
    const AR = mw('← '); // 화살표 부분 너비(← 와 → 는 같은 폭)
    const fitName = (name: string, maxW: number): string => ellipsize(name, Math.max(maxW - AR, SMALL_PX * 2), measure);
    const half = Math.floor((room - 8) / 2);
    let pn = info.prev ?? '';
    let nn = info.next ?? '';
    const total = () => (pn ? AR + mw(pn) : 0) + (nn ? AR + mw(nn) : 0) + (pn && nn ? 8 : 0);
    if (total() > room) {
      // 둘 다 있으면 더 긴 쪽부터 줄이고, 그래도 넘치면 둘을 반씩
      if (pn && nn) {
        if (mw(pn) >= mw(nn)) pn = fitName(pn, room - 8 - (AR + mw(nn))); else nn = fitName(nn, room - 8 - (AR + mw(pn)));
        if (total() > room) { pn = fitName(pn, half); nn = fitName(nn, half); }
      } else if (pn) pn = fitName(pn, room); else nn = fitName(nn, room);
    }
    const p = pn ? `← ${pn}` : '';
    const n = nn ? `${nn} →` : '';
    if (p) ops.push({ op: 'text', x: left + 2, y: y + 1, w: mw(p), px: SMALL_PX, text: p, color: STATION.ink });
    if (n) ops.push({ op: 'text', x: left + inner - 2 - mw(n), y: y + 1, w: mw(n), px: SMALL_PX, text: n, color: STATION.ink });
    y += BAND_H;
  }

  const h = y + PAD_Y + BORDER;
  ops.unshift({ op: 'plate', x: 0, y: 0, w, h, border: STATION.border, fill: STATION.fill, edge: BORDER, corner: 2 });
  return { kind: 'station', w, h, ops };
}

/**
 * 역 판. maxH(슬롯 높이)를 넘으면 덜 중요한 것부터 뺀다: 이전·다음 역 띠 → 영문 줄. 한글 이름·칩은 끝까지 지킨다.
 * (최악 '동대문역사문화공원'+영문 2줄은 띠를 빼야 슬롯 높이에 들어간다)
 */
export function layoutStationSign(info: PlaceSignInfo, measure: Measure, maxH = Infinity): SignLayout {
  for (const parts of [{ band: true, en: true }, { band: false, en: true }, { band: false, en: false }]) {
    const l = stationLayout(info, measure, parts);
    if (l.h <= maxH) return l;
  }
  return stationLayout(info, measure, { band: false, en: false });
}

/** 구·시 표지판 크기 (ADR-103, ADR-119). 판 폭은 고정 128. 외벽에 걸린 판이라 기둥은 없다 */
export const SIGN_W = 128;
const AREA_FACE = { rim: '#0a2a5e', edge: '#f3f6fb', fill: '#1559b5', ink: '#ffffff', sub: '#d6e6ff' };
/** 밤 반사용(밝게 덧그리는 판). 어둠 위에 얹어 도로 표지의 반사 도료처럼 보이게 한다(ADR-101) */
const AREA_FACE_LIT = { rim: '#27508f', edge: '#ffffff', fill: '#3b86e6', ink: '#ffffff', sub: '#eaf3ff' };

/** 오피스 지구 이름(ADR-138): 공백·가운뎃점('판교 테크노밸리', '강남·테헤란로')에서 끊는다. 두 줄 모두 maxW 안일 때만 */
export function splitAtBreak(text: string, measure: Measure, maxW: number, px = NAME_PX): [string, string] | null {
  const i = text.search(/[ ·]/);
  if (i <= 0) return null;
  const a = text[i] === '·' ? text.slice(0, i + 1) : text.slice(0, i), b = text.slice(i + 1);
  return b && measure(a, px) <= maxW && measure(b, px) <= maxW ? [a, b] : null;
}

/**
 * 구·시 이름판(ADR-103): 국내 도심 청색 안내 표지판 — 파란 판, 흰 테두리(둥근 모서리), 위에 한글 지역명(24px), 아래 로마자(12px).
 * 외벽에 걸린 판(ADR-119)이라 기둥·충돌이 없고 폭은 항상 128. 한글 4글자·로마자 15자(최장 Yeongdeungpo-gu)까지 한 줄에 들어간다.
 * '서울특별시'·'경기도' 보조 문구는 뺐다(도로 표지에 없고 판이 작아 글씨가 빽빽해짐 — 어느 시·도인지는 화면 제목·장소 고르기가 알려 준다).
 * lit=true면 밤 반사 덧그림(더 밝은 판 면).
 */
export function layoutAreaSign(info: PlaceSignInfo, measure: Measure, lit = false, maxH = Infinity): SignLayout {
  const c = lit ? AREA_FACE_LIT : AREA_FACE;
  const inner = SIGN_W - 2 * 6; // 테두리 2 + 안쪽 여백 4
  let names = [info.text];
  if (measure(info.text, NAME_PX) > inner) names = splitAtBreak(info.text, measure, inner + 4) ?? splitName(info.text, measure) ?? names; // 긴 이름은 두 줄
  let roman = info.en && measure(info.en, SMALL_PX) <= inner ? info.en : null; // 안 들어가면 로마자 줄을 뺀다(글자를 줄이지 않는다)
  const heightOf = (r: string | null): number => 1 + 1 + 3 + names.length * NAME_PX + (r ? 1 + EN_LINE : 0) + 3 + 1 + 1;
  if (roman && heightOf(roman) > maxH) roman = null; // 두 줄 이름(판교테크노밸리 등)은 슬롯 높이(66)에 로마자까지 못 넣는다 → 로마자를 뺀다(ADR-138)
  const faceH = heightOf(roman);
  const h = faceH;
  const ops: DrawOp[] = [];
  // 겉 테두리(짙은 남색 1px) → 흰 테두리 1px → 파란 면. 모서리는 계단식으로 둥글게
  ops.push({ op: 'plate', x: 0, y: 0, w: SIGN_W, h: faceH, border: c.rim, fill: c.edge, edge: 1, corner: 3 });
  ops.push({ op: 'plate', x: 2, y: 2, w: SIGN_W - 4, h: faceH - 4, border: c.fill, fill: c.fill, edge: 0, corner: 2 });
  let y = 1 + 1 + 3;
  for (const t of names) {
    const tw = measure(t, NAME_PX);
    ops.push({ op: 'text', x: Math.floor((SIGN_W - tw) / 2), y, w: tw, px: NAME_PX, text: t, color: c.ink });
    y += NAME_PX;
  }
  if (roman) {
    y += 1;
    const rw = measure(roman, SMALL_PX);
    ops.push({ op: 'text', x: Math.floor((SIGN_W - rw) / 2), y, w: rw, px: SMALL_PX, text: roman, color: c.sub });
  }
  return { kind: 'area', w: SIGN_W, h, ops };
}

/**
 * 옛스러운 현판 이름판(hanok_old_town, T68, ADR-141): 기와 한 줄 지붕을 인 현판. 한글 이름만(24px, 갈무리 12px의 2배), 로마자·칩 없음.
 * 폭은 164(안쪽 글자 폭 140) → 176(152) 순으로 넓히고 그래도 한 줄에 안 들어가면 공백·가운뎃점에서(없으면 균형) 두 줄로 나눈다. 글자는 줄이지 않는다.
 * 높이는 한 줄 48, 두 줄 65로 슬롯 높이(66) 안이다. 현판은 밤에도 따로 빛나지 않는다(초롱·담장 조명이 비춘다).
 */
export const PLAQUE_W = [164, 176] as const;
const PLAQUE_ROOF_H = 7;
const PLAQUE_ONE_BASE_H = 33; // 한 줄 현판 판자 면 높이(지붕 포함 48)
const PLAQUE_TWO_BASE_H = 50; // 두 줄(지붕 포함 65)
const PLAQUE_OUTLINE = '#281e30';
const PLAQUE_ROOF = ['#50586c', '#424a5e', '#343a4c', '#282c3c', '#222432'];
const PLAQUE_COLORS: Record<PlaqueStyle, { base: string; frame: string; ink: string; nail: string; hi: string }> = {
  wood: { base: '#a87446', frame: '#543422', ink: '#fcf0d0', nail: '#e2be5a', hi: '#ba8452' },
  ink: { base: '#242022', frame: '#d6aa3c', ink: '#f4cc60', nail: '#f4cc60', hi: '#363032' },
};

/** 장소 변형 번호 → 현판 종류: 변형 2(혼합형)만 먹빛·금, 나머지는 나무. tools/map_variants.py 의 HANOK_OLD_TOWN_VARIANTS 와 같다 */
export const hanokPlaque = (variant: number | undefined): PlaqueStyle => (variant === 2 ? 'ink' : 'wood');

export function layoutPlaque(info: PlaceSignInfo, measure: Measure, style: PlaqueStyle): SignLayout {
  const c = PLAQUE_COLORS[style];
  const textW = (w: number): number => w - 24; // 판자 면(w-20) 안쪽 좌우 2px 여유
  let w: number = PLAQUE_W[0];
  let names = [info.text];
  if (measure(info.text, NAME_PX) > textW(PLAQUE_W[0])) w = PLAQUE_W[1];
  if (measure(info.text, NAME_PX) > textW(w)) {
    names = splitAtBreak(info.text, measure, textW(w)) ?? splitName(info.text, measure) ?? names;
  }
  const baseH = names.length > 1 ? PLAQUE_TWO_BASE_H : PLAQUE_ONE_BASE_H;
  const boardH = baseH + 8;
  const h = PLAQUE_ROOF_H + boardH;
  const ops: DrawOp[] = [];
  // 기와 지붕: 위 다섯 줄은 짙어지는 기와 면, 다섯째 줄 아래 처마 끝 막새(4칸 주기 밝은 2칸), 맨 아래 그림자 줄. 양 끝 윗 모서리는 둥글게 비운다
  PLAQUE_ROOF.forEach((color, y) => ops.push({ op: 'rect', x: y === 0 ? 1 : 0, y, w: y === 0 ? w - 2 : w, h: 1, color }));
  ops.push({ op: 'rect', x: 0, y: 5, w, h: 1, color: '#464c5e' });
  for (let x = 1; x < w; x += 4) ops.push({ op: 'rect', x, y: 5, w: Math.min(2, w - x), h: 1, color: '#96969e' });
  ops.push({ op: 'rect', x: 0, y: 6, w, h: 1, color: '#242634' });
  // 현판: 바깥 윤곽 1 → 테두리 3 → 판자 면. 윗줄 하이라이트, 나뭇결(짧은 가로줄), 모서리 못
  const bx = 6, bw = w - 12, by = PLAQUE_ROOF_H;
  ops.push({ op: 'rect', x: bx, y: by, w: bw, h: boardH, color: PLAQUE_OUTLINE });
  ops.push({ op: 'rect', x: bx + 1, y: by + 1, w: bw - 2, h: boardH - 2, color: c.frame });
  const fx = bx + 4, fy = by + 4, fw = bw - 8;
  ops.push({ op: 'rect', x: fx, y: fy, w: fw, h: baseH, color: c.base });
  ops.push({ op: 'rect', x: fx, y: fy, w: fw, h: 1, color: c.hi });
  for (let k = 0; k < 9; k++) ops.push({ op: 'rect', x: fx + 6 + ((k * 29) % (fw - 40)), y: fy + 3 + ((k * 7) % (baseH - 6)), w: 12 + ((k * 5) % 14), h: 1, color: c.hi });
  for (const [nx, ny] of [[9, 10], [w - 12, 10], [9, h - 6], [w - 12, h - 6]]) ops.push({ op: 'rect', x: nx, y: ny, w: 2, h: 2, color: c.nail });
  names.forEach((t, i) => {
    const tw = measure(t, NAME_PX);
    const ty = names.length > 1 ? fy + 1 + i * NAME_PX : fy + Math.floor((baseH - NAME_PX) / 2) + 1;
    ops.push({ op: 'text', x: fx + Math.floor((fw - tw) / 2), y: ty, w: tw, px: NAME_PX, text: t, color: c.ink });
  });
  return { kind: 'plaque', w, h, ops };
}

/** 장소 목록의 한 장소 → 이름판 데이터. 서버가 `sign`(en·노선·이전/다음 역)을 주면 그대로 쓰고, 없으면 이름만으로 만든다 */
export function placeSignInfoOf(
  place: PlaceInfo | null | undefined,
  regions: readonly RegionInfo[],
): PlaceSignInfo {
  if (!place) return DEFAULT_PLACE_SIGN;
  const region = regions.find((r) => r.code === place.region) ?? null;
  const key = areaKeyOf(region);
  const type = place.kind === 'station' || place.kind === 'city' ? place.kind : 'gu';
  const raw = (place.sign ?? {}) as Record<string, unknown>;
  const str = (v: unknown): string | undefined => (typeof v === 'string' && v ? v : undefined);
  // 서버 regions.json 역 sign 키: name·roman·lines[{id,label}]·main_line·prev·next (구·시는 text·en). 노선은 대표 노선(main_line)을 맨 앞에 둔 id 목록으로
  const text = str(raw.text) ?? str(raw.name) ?? place.label;
  const en = str(raw.en) ?? str(raw.roman);
  const ids = Array.isArray(raw.lines)
    ? raw.lines.map((l) => (typeof l === 'string' ? l : str((l as { id?: unknown } | null)?.id))).filter((x): x is string => !!x)
    : [];
  const main = str(raw.main_line);
  const lines = main && ids.includes(main) ? [main, ...ids.filter((x) => x !== main)] : ids;
  const prev = str(raw.prev), next = str(raw.next);
  const number = str(raw.number);
  return {
    type,
    text,
    ...(en ? { en } : {}),
    ...(lines.length ? { lines } : {}),
    ...(prev ? { prev } : {}),
    ...(next ? { next } : {}),
    ...(number ? { number } : {}),
    ...(type === 'station' && place.template === 'subway_platform' ? { subway: true } : {}),
    ...(place.template === 'hanok_old_town' ? { plaque: hanokPlaque(place.variant) } : {}),
    group: key === 'gyeonggi' ? 'gyeonggi' : 'seoul',
    livingArea: key === 'gyeonggi' ? null : key,
  };
}

export function layoutPlaceSign(info: PlaceSignInfo, measure: Measure, maxH = Infinity, lit = false): SignLayout {
  if (info.plaque) return layoutPlaque(info, measure, info.plaque);
  return info.type === 'station' ? layoutStationSign(info, measure, maxH) : layoutAreaSign(info, measure, lit, maxH);
}

/** 계단 모서리: 줄(y)마다 왼쪽·오른쪽을 안으로 들이는 칸 수. corner=2 → [2,1], 3 → [3,1,1] */
export function cornerInsets(corner: number): number[] {
  if (corner <= 0) return [];
  if (corner === 1) return [1];
  if (corner === 2) return [2, 1];
  return [3, 1, 1];
}

/** 둥근(계단 모서리) 사각형을 줄 단위 사각형 목록으로. 위·아래 모서리 모두 */
export function roundedRuns(w: number, h: number, corner: number): { x: number; y: number; w: number; h: number }[] {
  const ins = cornerInsets(corner);
  const out: { x: number; y: number; w: number; h: number }[] = [];
  for (let y = 0; y < h; y++) {
    const fromEdge = Math.min(y, h - 1 - y);
    const i = fromEdge < ins.length ? ins[fromEdge] : 0;
    out.push({ x: i, y, w: w - 2 * i, h: 1 });
  }
  return out;
}

/** 반지름 r 로 둥글게 깎은 사각형을 줄 단위 사각형 목록으로(위·아래 모서리). inset = r - round(sqrt(r² - dy²)) */
export function roundedRunsR(w: number, h: number, r: number): { x: number; y: number; w: number; h: number }[] {
  const rr = Math.max(0, Math.min(r, Math.floor(Math.min(w, h) / 2)));
  const out: { x: number; y: number; w: number; h: number }[] = [];
  for (let y = 0; y < h; y++) {
    const dy = y < rr ? rr - y - 0.5 : y >= h - rr ? y - (h - rr) + 0.5 : 0;
    const inset = dy > 0 ? rr - Math.round(Math.sqrt(Math.max(0, rr * rr - dy * dy))) : 0;
    out.push({ x: inset, y, w: w - 2 * inset, h: 1 });
  }
  return out;
}

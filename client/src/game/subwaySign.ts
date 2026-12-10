/**
 * 지하 승강장(subway_platform, R18, ADR-120·122) 전용 그림 레이아웃. 글자 너비 측정 함수를 주입받는 순수 함수(placeSign.ts와 같은 방식)라 폰트 없이도 vitest로 검증한다.
 * 칠하는 일은 placeSignDraw.ts(paintPlaceSign)가 한다. 구·시 파란 판과 사거리 맵 역 판(layoutStationSign)은 그대로 두고, 여기서는 승강장 두 가지만 만든다.
 *
 *  1. 역명판(layoutSubwayPlate): 노선색 알약(164x50) + 양옆 이전·다음 역 띠(각 40) = 244x50. 왼쪽 번호 원, 한글 이름, 영문, 환승 칩.
 *     이름 규칙(R17 §17.6, 갈무리 12px 격자): 24px 한 줄 → 12px 한 줄 → 12px 두 줄. 영문은 12px 한 줄(길면 단어 단위로 자르고 '…'). 이름은 절대 자르지 않는다.
 *     ADR-094 '한글 이름 24px 고정'은 이 판에서만 풀려 12px로 줄 수 있다(ADR-123).
 *  2. 출입구 안내판(layoutSubwayBoard): 왼쪽 벽 가까이 선 48폭 안내판. 위 지하철 아이콘+출입구 번호, 가운데 역 이름(가로, 3글자씩 줄바꿈), 아래 노선 원. 이름은 절대 자르지 않는다.
 */
import { hexLuma, LINE_STYLES, SMALL_PX, NAME_PX, type DrawOp, type Measure, type PlaceSignInfo, type SignLayout } from './placeSign';

const INK = '#2a2f3a';
const SUB = '#5a6272';
const FILL = '#fbfbf8';
const WHITE = '#ffffff';
const UNKNOWN_LINE = '#7a8190';

export const PILL_W = 164;
export const PILL_H = 50;
const BORDER = 3;
const PAD = 3;
const CIRCLE = 26; // 번호 원 지름(번호가 길면 양끝이 둥근 막대로 늘어남)
const CHIP = 14;
export const STUB_W = 40; // 이전·다음 역 띠 바깥 폭(알약 밖으로 나오는 부분)
const STUB_H = 42;
const STUB_UNDER = 8; // 띠가 알약 밑으로 들어가는 부분
export const PLATE_W = PILL_W + 2 * STUB_W; // 244

export const shadeHex = (hex: string, k: number): string => {
  const n = parseInt(hex.slice(1), 16);
  const ch = (s: number) => Math.round(((n >> s) & 255) * k).toString(16).padStart(2, '0');
  return `#${ch(16)}${ch(8)}${ch(0)}`;
};

export interface LineStyle { label: string; color: string; light: boolean }
export function lineStyle(key: string): LineStyle {
  const s = LINE_STYLES[key] ?? { label: key.slice(0, 1) || '?', color: UNKNOWN_LINE };
  return { label: s.label, color: s.color, light: hexLuma(s.color) > 0.62 };
}

/** 가장 넓은 줄이 가장 좁아지는 자리에서 두 줄로 자른다(같으면 윗줄을 더 길게) */
function splitBalanced(text: string, measure: Measure, px: number): [string, string] | null {
  const ch = [...text];
  let best: [string, string] | null = null;
  let bw = Infinity;
  for (let i = 1; i < ch.length; i++) {
    const a = ch.slice(0, i).join(''), b = ch.slice(i).join('');
    const w = Math.max(measure(a, px), measure(b, px));
    if (w <= bw) { bw = w; best = [a, b]; }
  }
  return best;
}

/** 폭을 넘으면 끝을 '…'로(영문은 단어 단위 먼저, 첫 단어도 안 들어가면 글자 단위) */
function ellipsize(text: string, maxW: number, measure: Measure, px: number): string {
  if (measure(text, px) <= maxW) return text;
  if (/\s/.test(text)) {
    const ws = text.split(/\s+/);
    while (ws.length > 1 && measure(`${ws.join(' ')}…`, px) > maxW) ws.pop();
    if (measure(`${ws.join(' ')}…`, px) <= maxW) return `${ws.join(' ')}…`;
  }
  const ch = [...text];
  while (ch.length > 1 && measure(`${ch.join('')}…`, px) > maxW) ch.pop();
  return `${ch.join('')}…`;
}

/** 띠 안 이웃 역 이름: 3자 이하 한 줄, 4~6자 두 줄(균형), 7자 이상은 앞 5자 + '…'(두 줄) — 이웃 역은 보조 정보라 줄여도 된다(ADR-119 ⑤) */
export function stubLines(name: string, measure: Measure): { lines: string[]; cut: boolean } {
  const lim = STUB_W - 4;
  if (measure(name, SMALL_PX) <= lim) return { lines: [name], cut: false };
  const ch = [...name];
  const cut = ch.length > 6;
  const t = cut ? `${ch.slice(0, 5).join('')}…` : name;
  const two = splitBalanced(t, measure, SMALL_PX);
  return { lines: two && Math.max(measure(two[0], SMALL_PX), measure(two[1], SMALL_PX)) <= lim ? two : [ellipsize(t, lim, measure, SMALL_PX)], cut };
}

export interface SubwayPlateLayout extends SignLayout {
  /** T1 = 24px 한 줄, T2a = 12px 한 줄, T2b = 12px 두 줄 */
  tier: 'T1' | 'T2a' | 'T2b';
  nameLines: string[];
  /** 이름이 놓이는 영역 폭(번호 원·칩 열을 뺀 값) */
  area: number;
  /** 영문 줄(잘렸으면 끝이 '…'), 영문이 없으면 null */
  english: string | null;
  englishCut: boolean;
  /** 번호 원 안 글자(역 번호, 없으면 대표 노선 약칭) */
  circleText: string;
  /** 환승 칩 글자(대표 노선 제외, 노선 순서대로) */
  chipLabels: string[];
}

export function layoutSubwayPlate(info: PlaceSignInfo, measure: Measure): SubwayPlateLayout {
  const lines = info.lines && info.lines.length ? info.lines : [];
  const main = lineStyle(lines[0] ?? '');
  const others = lines.slice(1).map(lineStyle);
  const numText = info.number || main.label; // 번호가 없는 41곳: 노선 약칭('1'·'경'·'신'…)을 원에 넣는다
  const tw = measure(numText, SMALL_PX);
  const cw = Math.max(CIRCLE, tw + 8);
  const cols = others.length === 0 ? 0 : others.length <= 2 ? 1 : 2;
  const chipsW = cols ? cols * CHIP + (cols - 1) * 2 + 4 : 0;
  const innerL = BORDER + PAD + cw + 4;
  const innerR = PILL_W - BORDER - 4 - chipsW;
  const area = innerR - innerL;

  let tier: SubwayPlateLayout['tier'];
  let nameLines: string[];
  let px: number;
  if (measure(info.text, NAME_PX) <= area) { tier = 'T1'; nameLines = [info.text]; px = NAME_PX; } else {
    px = SMALL_PX;
    if (measure(info.text, SMALL_PX) <= area) { tier = 'T2a'; nameLines = [info.text]; } else {
      tier = 'T2b';
      nameLines = splitBalanced(info.text, measure, SMALL_PX) ?? [info.text];
    }
  }
  const lh = px === NAME_PX ? NAME_PX : 13;
  let en = info.en ?? '';
  let englishCut = false;
  if (en && measure(en, SMALL_PX) > area) { en = ellipsize(en, area, measure, SMALL_PX); englishCut = true; }
  const blockH = nameLines.length * lh + (en ? 2 + SMALL_PX : 0);
  const top = BORDER + Math.floor((PILL_H - 2 * BORDER - blockH) / 2) + 1; // 24px 글자 잉크가 줄 위로 1px 올라오므로 1px 내림

  const ops: DrawOp[] = [];
  const onLine = main.light ? INK : WHITE;
  const dark = shadeHex(main.color, 0.62);
  const x0 = STUB_W;
  const sy = Math.floor((PILL_H - STUB_H) / 2);
  // 양옆 띠(알약 밑에 먼저 깔린다)
  for (const side of ['prev', 'next'] as const) {
    const name = info[side];
    if (!name) continue;
    const sx = side === 'prev' ? 0 : PLATE_W - (x0 + STUB_UNDER);
    const w = x0 + STUB_UNDER;
    ops.push({ op: 'rrect', x: sx, y: sy, w, h: STUB_H, r: 4, color: dark });
    ops.push({ op: 'rrect', x: sx + (side === 'prev' ? 1 : 0), y: sy + 1, w: w - 1, h: STUB_H - 2, r: 3, color: main.color });
    const arrow = side === 'prev' ? '←' : '→';
    const aw = measure(arrow, SMALL_PX);
    ops.push({ op: 'text', x: side === 'prev' ? sx + 3 : sx + w - 3 - aw, y: sy + 2, w: aw, px: SMALL_PX, text: arrow, color: onLine });
    stubLines(name, measure).lines.forEach((t, i) => {
      const w2 = measure(t, SMALL_PX);
      ops.push({ op: 'text', x: side === 'prev' ? sx + 3 : sx + w - 3 - w2, y: sy + 2 + SMALL_PX + i * SMALL_PX, w: w2, px: SMALL_PX, text: t, color: onLine });
    });
  }
  // 알약: 바깥 1px 어두운 노선색 + 노선색 2px + 안쪽 흰 면
  ops.push({ op: 'rrect', x: x0, y: 0, w: PILL_W, h: PILL_H, r: 14, color: dark });
  ops.push({ op: 'rrect', x: x0 + 1, y: 1, w: PILL_W - 2, h: PILL_H - 2, r: 13, color: main.color });
  ops.push({ op: 'rrect', x: x0 + BORDER, y: BORDER, w: PILL_W - 2 * BORDER, h: PILL_H - 2 * BORDER, r: 11, color: FILL });
  // 번호 원
  const cx = x0 + BORDER + PAD;
  const cy = Math.floor((PILL_H - CIRCLE) / 2);
  ops.push({ op: 'rrect', x: cx, y: cy, w: cw, h: CIRCLE, r: 13, color: main.color });
  ops.push({ op: 'text', x: cx + Math.floor((cw - tw) / 2), y: cy + Math.floor((CIRCLE - SMALL_PX) / 2) + 1, w: tw, px: SMALL_PX, text: numText, color: onLine });
  // 이름·영문
  const aL = x0 + innerL;
  let y = top;
  for (const t of nameLines) {
    const w = measure(t, px);
    ops.push({ op: 'text', x: aL + Math.floor((area - w) / 2), y, w, px, text: t, color: INK });
    y += lh;
  }
  if (en) {
    y += 2;
    const w = measure(en, SMALL_PX);
    ops.push({ op: 'text', x: aL + Math.floor((area - w) / 2), y, w, px: SMALL_PX, text: en, color: SUB });
  }
  // 환승 노선 칩
  if (cols) {
    const chipX = x0 + PILL_W - BORDER - 4 - (cols * CHIP + (cols - 1) * 2);
    const rows = Math.ceil(others.length / cols);
    const totalH = rows * CHIP + (rows - 1) * 2;
    others.forEach((c, i) => {
      const px0 = chipX + (i % cols) * (CHIP + 2);
      const py0 = Math.floor((PILL_H - totalH) / 2) + Math.floor(i / cols) * (CHIP + 2);
      if (c.light) ops.push({ op: 'rect', x: px0, y: py0, w: CHIP, h: CHIP, color: INK }, { op: 'rect', x: px0 + 1, y: py0 + 1, w: CHIP - 2, h: CHIP - 2, color: c.color });
      else ops.push({ op: 'rect', x: px0 + 1, y: py0, w: CHIP - 2, h: CHIP, color: c.color }, { op: 'rect', x: px0, y: py0 + 1, w: CHIP, h: CHIP - 2, color: c.color });
      ops.push({ op: 'text', x: px0 + 1, y: py0 + 1, w: SMALL_PX, px: SMALL_PX, text: c.label, color: c.light ? INK : WHITE });
    });
  }
  return { kind: 'subway', w: PLATE_W, h: PILL_H, ops, tier, nameLines, area, english: en || null, englishCut, circleText: numText, chipLabels: others.map((c) => c.label) };
}

// ---------------------------------------------------------------- 출입구 안내판 (ADR-122)
export const BOARD_W = 48;
export const BOARD_MAX_H = 96; // 맵 슬롯 높이(entrance_sign). 안내판이 이보다 커지면 안 된다
const FACE_X = 2;
const FACE_W = BOARD_W - 2 * FACE_X; // 44
const NAME_LIMIT = FACE_W - 2; // 이름 한 줄 최대 폭
const NAME_LH = 13;
const DOT = 13; // 노선 원 지름
const DOT_GAP = 2;
const DOTS_PER_ROW = 3;
const FOOT = 6;
const YELLOW = '#ecc428';
const TRAIN_GLYPH = ['00111100', '01111110', '01000010', '01000010', '01111110', '01011010', '00100100'];

/** 이름을 가로로 줄바꿈한다. 글자 단위(한글)로 줄 수가 가장 적게, 그 안에서 줄 폭이 고르게. 어떤 글자도 버리지 않는다 */
export function wrapName(text: string, measure: Measure, limit: number = NAME_LIMIT, px: number = SMALL_PX): string[] {
  const chars = [...text];
  const greedy = (lim: number): string[] => {
    const out: string[] = [];
    let cur = '';
    for (const c of chars) {
      if (cur && measure(cur + c, px) > lim) { out.push(cur); cur = c; } else cur += c;
    }
    if (cur) out.push(cur);
    return out;
  };
  const base = greedy(limit);
  const n = base.length;
  if (n <= 1) return base;
  const widest = Math.max(...chars.map((c) => measure(c, px)));
  for (let lim = Math.max(widest, Math.ceil(measure(text, px) / n)); lim < limit; lim++) {
    const g = greedy(lim);
    if (g.length <= n) return g;
  }
  return base;
}

export interface SubwayBoardLayout extends SignLayout { nameLines: string[]; dotRows: number }

export function layoutSubwayBoard(info: PlaceSignInfo, measure: Measure): SubwayBoardLayout {
  const nameLines = wrapName(info.text, measure);
  const dots = (info.lines && info.lines.length ? info.lines : []).map(lineStyle);
  const dotRows = Math.max(1, Math.ceil(dots.length / DOTS_PER_ROW));
  const ops: DrawOp[] = [];
  const nameTop = 22;
  const sepY = nameTop + nameLines.length * NAME_LH + 1;
  const dotTop = sepY + 4;
  const dotsH = dotRows * DOT + (dotRows - 1) * DOT_GAP;
  const faceBottom = dotTop + dotsH + 3;
  const panelH = faceBottom + 2;
  const h = panelH + FOOT;
  // 받침 두 다리 + 밑판(밑동 줄 안), 패널 틀, 짙은 청회색 면
  ops.push({ op: 'rect', x: 9, y: panelH, w: 4, h: FOOT - 1, color: '#6a7288' }, { op: 'rect', x: 35, y: panelH, w: 4, h: FOOT - 1, color: '#6a7288' });
  ops.push({ op: 'rect', x: 5, y: h - 2, w: BOARD_W - 10, h: 2, color: '#3c4254' });
  ops.push({ op: 'rrect', x: 0, y: 0, w: BOARD_W, h: panelH, r: 3, color: '#282030' });
  ops.push({ op: 'rrect', x: 1, y: 1, w: BOARD_W - 2, h: panelH - 2, r: 2, color: '#c6ceda' });
  ops.push({ op: 'rrect', x: FACE_X, y: FACE_X, w: FACE_W, h: panelH - 4, r: 2, color: '#4c5a68' });
  // 위: 지하철 아이콘(노란 칸 + 열차) + 출입구 번호(노란 원)
  ops.push({ op: 'rrect', x: 5, y: 4, w: 18, h: 13, r: 2, color: YELLOW });
  TRAIN_GLYPH.forEach((row, yy) => [...row].forEach((v, xx) => { if (v === '1') ops.push({ op: 'rect', x: 5 + 5 + xx, y: 4 + 3 + yy, w: 1, h: 1, color: '#3c3828' }); }));
  const exitNo = '1'; // 출입구 번호는 데이터가 없어 모든 역이 1(R17부터의 임시 값 그대로)
  const ew = measure(exitNo, SMALL_PX);
  ops.push({ op: 'rrect', x: 27, y: 4, w: DOT, h: DOT, r: 6, color: YELLOW });
  ops.push({ op: 'text', x: 27 + Math.floor((DOT - ew) / 2), y: 4, w: ew, px: SMALL_PX, text: exitNo, color: '#3c3828' });
  ops.push({ op: 'rect', x: 5, y: 19, w: BOARD_W - 10, h: 1, color: '#7e92a2' });
  // 가운데: 역 이름(가로)
  nameLines.forEach((t, i) => {
    const w = measure(t, SMALL_PX);
    ops.push({ op: 'text', x: FACE_X + Math.floor((FACE_W - w) / 2), y: nameTop + i * NAME_LH, w, px: SMALL_PX, text: t, color: WHITE });
  });
  ops.push({ op: 'rect', x: 5, y: sepY, w: BOARD_W - 10, h: 1, color: '#7e92a2' });
  // 아래: 노선 원(대표 노선이 맨 앞, 한 줄 3개)
  dots.forEach((d, i) => {
    const row = Math.floor(i / DOTS_PER_ROW);
    const inRow = Math.min(DOTS_PER_ROW, dots.length - row * DOTS_PER_ROW);
    const total = inRow * DOT + (inRow - 1) * DOT_GAP;
    const x = FACE_X + Math.floor((FACE_W - total) / 2) + (i % DOTS_PER_ROW) * (DOT + DOT_GAP);
    const y = dotTop + row * (DOT + DOT_GAP);
    const lw = measure(d.label, SMALL_PX);
    ops.push({ op: 'rrect', x, y, w: DOT, h: DOT, r: 6, color: d.color });
    ops.push({ op: 'text', x: x + Math.floor((DOT - lw) / 2), y, w: lw, px: SMALL_PX, text: d.label, color: d.light ? INK : WHITE });
  });
  return { kind: 'board', w: BOARD_W, h, ops, nameLines, dotRows };
}

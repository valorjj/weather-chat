import { GLYPHS, ICONS, ICON_COLORS } from '../game/billboard';
import type { ForecastIconKey } from './forecastModel';

/** 도트 그림 → canvas 헬퍼. 전광판의 5x7 숫자·8x8 아이콘 비트맵을 정수 배율로 크게 그린다(ADR-053). 외부 폰트·이미지 없음 */

const EXTRA_GLYPHS: Record<string, string[]> = {
  '.': ['0', '0', '0', '0', '0', '0', '1'],
  '%': ['11001', '11010', '00010', '00100', '01000', '01011', '10011'],
  '<': ['00010', '00100', '01000', '10000', '01000', '00100', '00010'],
  '?': ['01110', '10001', '00001', '00110', '00100', '00000', '00100'],
};
const ALL_GLYPHS: Record<string, string[]> = { ...GLYPHS, ...EXTRA_GLYPHS };

const PALETTE: Record<string, string> = {
  ...ICON_COLORS,
  M: '#f4e9a8', m: '#c9b96a', Q: '#9fabc0', T: '#7c869a', k: '#2a2230', P: '#d9c2ff',
};

const NEW_ICONS: Record<'moon' | 'partlyNight' | 'shower' | 'sleet' | 'unknown', string[]> = {
  moon: [
    '...MMM..',
    '..MM....',
    '.MM...S.',
    '.MM.....',
    '.MM.....',
    '..MM..S.',
    '...MMMM.',
    '........',
  ],
  partlyNight: [
    '.MM.....',
    'M..S.WW.',
    'M...WWWW',
    '.M.WWWWW',
    '...WWWWW',
    '..GGGGGG',
    '........',
    '........',
  ],
  shower: [
    '.Y......',
    'Y.GGG...',
    '.GGGGG..',
    'GGGGGGGG',
    '.GGGGGG.',
    '.B..B..B',
    '..B..B..',
    '.B..B..B',
  ],
  sleet: [
    '..GGG...',
    '.GGGGG..',
    'GGGGGGGG',
    'GGGGGGGG',
    '.GGGGGG.',
    '.B..S..B',
    '..S..B..',
    '.B..S..B',
  ],
  unknown: [
    '.TTTTTT.',
    'T......T',
    'T.QQQQ.T',
    'T....Q.T',
    'T...Q..T',
    'T......T',
    'T...Q..T',
    '.TTTTTT.',
  ],
};

export function iconRows(key: ForecastIconKey): string[] {
  if (key === 'sun' || key === 'partly' || key === 'cloud' || key === 'rain' || key === 'snow') return ICONS[key];
  return NEW_ICONS[key];
}

function blank(w: number, h: number, scale: number): { c: HTMLCanvasElement; g: CanvasRenderingContext2D } {
  const c = document.createElement('canvas');
  c.width = w * scale;
  c.height = h * scale;
  c.style.width = `${w * scale}px`;
  c.style.height = `${h * scale}px`;
  c.setAttribute('aria-hidden', 'true');
  const g = c.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  return { c, g };
}

/** 아이콘 하나(8x8)를 scale 배로 그린다 */
export function iconCanvas(key: ForecastIconKey, scale: number): HTMLCanvasElement {
  const rows = iconRows(key);
  const { c, g } = blank(8, 8, scale);
  rows.forEach((row, y) => [...row].forEach((ch, x) => {
    const col = PALETTE[ch];
    if (col) { g.fillStyle = col; g.fillRect(x * scale, y * scale, scale, scale); }
  }));
  return c;
}

export function textWidthPx(text: string): number {
  let w = 0;
  for (const ch of text) w += (ALL_GLYPHS[ch]?.[0].length ?? 0) + 1;
  return Math.max(0, w - 1);
}

/** 5x7 도트 글자 줄. 없는 글자는 건너뛴다 */
export function textCanvas(text: string, color: string, scale: number): HTMLCanvasElement {
  const { c, g } = blank(Math.max(1, textWidthPx(text)), 7, scale);
  g.fillStyle = color;
  let x = 0;
  for (const ch of text) {
    const glyph = ALL_GLYPHS[ch];
    if (!glyph) continue;
    glyph.forEach((row, y) => [...row].forEach((bit, i) => { if (bit === '1') g.fillRect((x + i) * scale, y * scale, scale, scale); }));
    x += glyph[0].length + 1;
  }
  return c;
}

// ---- 바람 화살표 (7x7). 북·북동 두 장을 90° 돌려 8방향을 만든다
const ARROW_N = [
  '...#...',
  '..###..',
  '.#.#.#.',
  '...#...',
  '...#...',
  '...#...',
  '.......',
];
const ARROW_NE = [
  '..#####',
  '....###',
  '...#.##',
  '..#...#',
  '.#.....',
  '#......',
  '.......',
];

function rotateCW(rows: string[]): string[] {
  const n = rows.length;
  return Array.from({ length: n }, (_, y) => [...Array(n).keys()].map((x) => rows[n - 1 - x][y]).join(''));
}

/** 0=북, 1=북동, 2=동 … 7=북서 (windArrowIndex와 같은 순서) */
export function arrowRows(idx: number): string[] {
  const base = idx % 2 === 0 ? ARROW_N : ARROW_NE;
  let rows = base;
  for (let i = 0; i < Math.floor(idx / 2); i++) rows = rotateCW(rows);
  return rows;
}

export function arrowCanvas(idx: number, color: string, scale: number): HTMLCanvasElement {
  const rows = arrowRows(idx);
  const { c, g } = blank(7, 7, scale);
  g.fillStyle = color;
  rows.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === '#') g.fillRect(x * scale, y * scale, scale, scale); }));
  return c;
}

/** 강수확률 막대: segments칸 중 fill칸을 채운다. 칸 폭 3 + 틈 1 논리 픽셀, 높이 4 */
export function popBarCanvas(fill: number, segments: number, scale: number, on: string, off: string): HTMLCanvasElement {
  const w = segments * 4 - 1;
  const { c, g } = blank(w, 4, scale);
  for (let i = 0; i < segments; i++) {
    g.fillStyle = i < fill ? on : off;
    g.fillRect(i * 4 * scale, 0, 3 * scale, 4 * scale);
  }
  return c;
}

/** 기온 계단 선 그래프 한 장. 선 아래는 체크무늬(디더)로 채운다 */
export function graphCanvas(
  line: [number, number][], ys: (number | null)[], cellW: number, h: number, scale: number,
  colors: { line: string; fill: string; dot: string },
): HTMLCanvasElement {
  const { c, g } = blank(ys.length * cellW, h, scale);
  const px = (x: number, y: number, col: string): void => { g.fillStyle = col; g.fillRect(x * scale, y * scale, scale, scale); };
  ys.forEach((y, i) => {
    if (y === null) return;
    for (let x = i * cellW + 1; x < i * cellW + cellW - 1; x++) {
      for (let yy = y + 2; yy < h; yy++) if ((x + yy) % 2 === 0) px(x, yy, colors.fill);
    }
  });
  for (const [x, y] of line) px(x, y, colors.line);
  ys.forEach((y, i) => {
    if (y === null) return;
    const cx = i * cellW + Math.floor(cellW / 2) - 1;
    for (let dy = -1; dy <= 2; dy++) for (let dx = -1; dx <= 2; dx++) px(cx + dx, y + dy - 0, colors.dot);
    px(cx, y, colors.line); px(cx + 1, y, colors.line); px(cx, y + 1, colors.line); px(cx + 1, y + 1, colors.line);
  });
  return c;
}

// ---- 현황판 섹션 리본 아이콘 (8x8, ADR-055)
export type SectionIconKey = 'kma' | 'gap' | 'diary' | 'mood' | 'keys' | 'props' | 'reports';
const SECTION_ICONS: Record<SectionIconKey, string[]> = {
  kma: ICONS.partly,
  gap: [ // 위·아래 화살표: 예보와 체감의 차이
    '........',
    '.Y....B.',
    'YYY...B.',
    '.Y....B.',
    '.Y...BBB',
    '.Y....B.',
    '........',
    '........',
  ],
  diary: [ // 달력: 오늘 하루의 기록
    '.WWWWWW.',
    'WBBBBBBW',
    'WWWWWWWW',
    'WkWkWkWW',
    'WWWWWWWW',
    'WkWkWWWW',
    'WWWWWWWW',
    '.WWWWWW.',
  ],
  mood: [
    '..YYYY..',
    '.YYYYYY.',
    'YYkYYkYY',
    'YYkYYkYY',
    'YkYYYYkY',
    'YYkkkkYY',
    '.YYYYYY.',
    '..YYYY..',
  ],
  keys: [
    '.WWWWWW.',
    'WWWWWWWW',
    'WkWkWkWW',
    'WWWWWWWW',
    '.WWWWWW.',
    '..WW....',
    '..W.....',
    '........',
  ],
  props: [
    '..BBBB..',
    '.BBBBBB.',
    'BBBBBBBB',
    'B.BB.BB.',
    '...W....',
    '...W....',
    '.WWW....',
    '........',
  ],
  reports: [
    '.WWWWWW.',
    '.WkkkkW.',
    '.WWWWWW.',
    '.WkkkkW.',
    '.WWWWWW.',
    '.WkkkWW.',
    '.WWWWWW.',
    '........',
  ],
};

export function sectionIconRows(key: SectionIconKey): string[] { return SECTION_ICONS[key]; }

/** 임의의 도트 행렬을 scale 배로 그린다(PALETTE 글자 + extra로 덮어쓰기) */
export function bitmapCanvas(rows: string[], scale: number, extra: Record<string, string> = {}): HTMLCanvasElement {
  const { c, g } = blank(rows[0].length, rows.length, scale);
  rows.forEach((row, y) => [...row].forEach((ch, x) => {
    const col = extra[ch] ?? PALETTE[ch];
    if (col) { g.fillStyle = col; g.fillRect(x * scale, y * scale, scale, scale); }
  }));
  return c;
}

export function sectionIconCanvas(key: SectionIconKey, scale: number): HTMLCanvasElement {
  const { c, g } = blank(8, 8, scale);
  SECTION_ICONS[key].forEach((row, y) => [...row].forEach((ch, x) => {
    const col = PALETTE[ch];
    if (col) { g.fillStyle = col; g.fillRect(x * scale, y * scale, scale, scale); }
  }));
  return c;
}

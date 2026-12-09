import type { KmaPrecip, KmaSky, KmaSnapshot } from '../protocol';

/**
 * 광장 전광판 도트 그림 (ADR-050/052). 외부 폰트·이미지 없이 5x7 숫자 비트맵과 8x8 아이콘을 코드로 정의하고,
 * 순수 함수로 [x, y, 색] 목록을 만든다. Phaser 쪽(PlazaScene)은 이 목록을 CanvasTexture에 그리기만 한다.
 */

export const BILLBOARD_W = 116; // ADR-072: 숫자 2배·글자 라벨 줄을 안에 넣으려 80x16 → 116x36 (최악 '-18° -31°'도 테두리와 4px 여유)
export const BILLBOARD_H = 36;

export type Px = [x: number, y: number, color: string];

export type BillboardIcon = 'sun' | 'partly' | 'cloud' | 'rain' | 'snow' | 'thermo' | 'none';

/** 아이콘 + 숫자 한 묶음 */
export interface BillboardItem {
  icon: BillboardIcon;
  /** 표시할 글자: 숫자·'-'·'°' */
  text: string;
  /** 글자색 */
  color: string;
}

/** 전광판 한 화면: 묶음 1~2개를 가운데 정렬로 나란히 (번갈아 바꾸지 않는다) */
export interface BillboardFrame {
  items: BillboardItem[];
}

const COLORS = {
  frame: '#2f3442', frameHi: '#454c60', bg: '#0a0d13',
  temp: '#ffcf5a', feel: '#6fd8ff', off: '#7c869a',
};

export const ICON_COLORS: Record<string, string> = {
  Y: '#ffd24a', y: '#ff9f2e', W: '#eef3fa', G: '#9fabc0', B: '#5cc8ff', S: '#ffffff', R: '#ff5a5a',
};

export const ICONS: Record<Exclude<BillboardIcon, 'none'>, string[]> = {
  sun: [
    '...yy...',
    '.y.YY.y.',
    '..YYYY..',
    'yYYYYYYy',
    'yYYYYYYy',
    '..YYYY..',
    '.y.YY.y.',
    '...yy...',
  ],
  partly: [
    '..y.....',
    '.YYY.WW.',
    'yYYYWWWW',
    '.YYWWWWW',
    '..WWWWWW',
    '..WWWWWW',
    '...GGGG.',
    '........',
  ],
  cloud: [
    '........',
    '..WWW...',
    '.WWWWW..',
    '.WWWWWWW',
    'WWWWWWWW',
    'WWWWWWWW',
    '.GGGGGG.',
    '........',
  ],
  rain: [
    '..GGG...',
    '.GGGGG..',
    'GGGGGGGG',
    'GGGGGGGG',
    '.GGGGGG.',
    '.B..B..B',
    '..B..B..',
    '.B..B..B',
  ],
  snow: [
    '..GGG...',
    '.GGGGG..',
    'GGGGGGGG',
    'GGGGGGGG',
    '.GGGGGG.',
    '.S..S..S',
    '..S..S..',
    '.S..S..S',
  ],
  thermo: [
    '...WW...',
    '...WW...',
    '...WW...',
    '...RR...',
    '..RRRR..',
    '..RRRR..',
    '...RR...',
    '........',
  ],
};

const GLYPH_H = 7;
export const GLYPHS: Record<string, string[]> = {
  '0': ['01110', '10001', '10011', '10101', '11001', '10001', '01110'],
  '1': ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
  '2': ['01110', '10001', '00001', '00010', '00100', '01000', '11111'],
  '3': ['11110', '00001', '00001', '01110', '00001', '00001', '11110'],
  '4': ['00010', '00110', '01010', '10010', '11111', '00010', '00010'],
  '5': ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
  '6': ['00110', '01000', '10000', '11110', '10001', '10001', '01110'],
  '7': ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
  '8': ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
  '9': ['01110', '10001', '10001', '01111', '00001', '00010', '01100'],
  '-': ['000', '000', '000', '111', '000', '000', '000'],
  '°': ['010', '101', '010', '000', '000', '000', '000'],
};

export function textWidth(text: string): number {
  let w = 0;
  for (const ch of text) w += (GLYPHS[ch]?.[0].length ?? 0) + 1;
  return Math.max(0, w - 1);
}

/** 기상청 하늘·강수 → 아이콘 (강수가 하늘보다 우선) */
export function billboardIcon(precip: KmaPrecip, sky: KmaSky | null): BillboardIcon {
  if (precip === 'RAIN' || precip === 'SHOWER' || precip === 'DRIZZLE') return 'rain';
  if (precip !== 'NONE') return 'snow';
  if (sky === 'CLEAR') return 'sun';
  if (sky === 'PARTLY_CLOUDY') return 'partly';
  if (sky === 'CLOUDY') return 'cloud';
  return 'none';
}

const deg = (v: number): string => `${Math.round(v)}°`;

/** 전광판 화면. 기온(하늘 아이콘·노랑) + 체감(온도계·하늘색)을 나란히. 체감이 없거나 기온과 같으면 기온만, 실황 없음·지연이면 '--°' */
export function billboardFrame(kma: KmaSnapshot | null | undefined): BillboardFrame {
  if (!kma || kma.stale || kma.temp_c === null) return { items: [{ icon: 'none', text: '--°', color: COLORS.off }] };
  const items: BillboardItem[] = [{ icon: billboardIcon(kma.precip, kma.sky), text: deg(kma.temp_c), color: COLORS.temp }];
  if (kma.feels_like_c !== null && Math.round(kma.feels_like_c) !== Math.round(kma.temp_c)) {
    items.push({ icon: 'thermo', text: deg(kma.feels_like_c), color: COLORS.feel });
  }
  return { items };
}

/** 화면 낭독용 문구: "기온 7도, 체감온도 5도" */
export function billboardLabel(kma: KmaSnapshot | null | undefined): string {
  if (!kma || kma.stale || kma.temp_c === null) return '기온 정보 없음';
  const f = billboardFrame(kma);
  const t = Math.round(kma.temp_c);
  return f.items.length > 1 ? `기온 ${t}도, 체감온도 ${Math.round(kma.feels_like_c as number)}도` : `기온 ${t}도`;
}

/** 전광판 안 글자 라벨 (ADR-072): 기온 묶음은 '기온', 체감 묶음(온도계 아이콘)은 '체감온도' */
export interface BillboardLabel {
  text: string;
  /** 패널 왼쪽 위 기준, 라벨 가운데 x (원본 픽셀) */
  cx: number;
  color: string;
}

const ICON_W = 8;
const ICON_GAP = 2; // 아이콘과 숫자 사이
const NUM_SCALE = 2; // 숫자는 5x7 비트맵을 2배(10x14)로 키워 그린다
const NUM_GAP = 2; // 2배 글자 사이 간격
const COL_W = 52; // 묶음 하나의 칸 폭 (가장 넓은 묶음 '-18°' 48px + 좌우 2px)
const COL_GAP = 4; // 두 칸 사이
const NUM_TOP = 5; // 숫자 줄 윗변
const NUM_H = GLYPH_H * NUM_SCALE; // 14
/** 글자 라벨 줄: 패널 안쪽 아래 (윗변·아랫변 원본 픽셀). DOM 라벨이 이 띠 가운데에 놓인다 */
export const BILLBOARD_LABEL_TOP = NUM_TOP + NUM_H + 2; // 21
export const BILLBOARD_LABEL_BOTTOM = BILLBOARD_H - 3; // 33

/** 2배 숫자 글자열의 가로 폭 */
export function textWidth2x(text: string): number {
  let w = 0;
  for (const ch of text) { const g = GLYPHS[ch]; if (g) w += g[0].length * NUM_SCALE + NUM_GAP; }
  return Math.max(0, w - NUM_GAP);
}

/** 묶음 하나의 가로 폭(아이콘이 없으면 숫자만) */
export function itemWidth(item: BillboardItem): number {
  return (item.icon === 'none' ? 0 : ICON_W + ICON_GAP) + textWidth2x(item.text);
}

/** 묶음별 칸 시작 x: 묶음이 1개면 가운데 한 칸, 2개면 좌·우 칸 */
function columnStarts(count: number): number[] {
  const total = count * COL_W + COL_GAP * Math.max(0, count - 1);
  const first = Math.floor((BILLBOARD_W - total) / 2);
  return Array.from({ length: count }, (_, i) => first + i * (COL_W + COL_GAP));
}

/** 전광판 안에 넣을 글자 라벨. 실황이 없어 '--°'만 있을 때는 없음 */
export function billboardLabels(frame: BillboardFrame): BillboardLabel[] {
  const cols = columnStarts(frame.items.length);
  const out: BillboardLabel[] = [];
  frame.items.forEach((it, i) => {
    if (it.text === '--°') return;
    out.push({ text: it.icon === 'thermo' ? '체감온도' : '기온', cx: cols[i] + COL_W / 2, color: it.color });
  });
  return out;
}

/** 한 화면을 [x, y, 색] 픽셀 목록으로 만든다 (패널 BILLBOARD_W x BILLBOARD_H). 묶음은 칸 안 가운데, 글자 라벨 띠는 비워 둔다 */
export function renderBillboard(frame: BillboardFrame): Px[] {
  const px: Px[] = [];
  const rect = (x: number, y: number, w: number, h: number, c: string): void => {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) px.push([x + i, y + j, c]);
  };
  rect(0, 0, BILLBOARD_W, BILLBOARD_H, COLORS.frame);
  rect(1, 1, BILLBOARD_W - 2, 1, COLORS.frameHi); // 윗변 하이라이트
  rect(2, 2, BILLBOARD_W - 4, BILLBOARD_H - 4, COLORS.bg);

  const cols = columnStarts(frame.items.length);
  const noLabel = frame.items.every((it) => it.text === '--°');
  const top = noLabel ? NUM_TOP + 4 : NUM_TOP; // 라벨이 없으면 숫자를 세로 가운데로
  frame.items.forEach((item, n) => {
    let x = cols[n] + Math.floor((COL_W - itemWidth(item)) / 2);
    if (item.icon !== 'none') {
      const iy = top + Math.floor((NUM_H - 8) / 2);
      ICONS[item.icon].forEach((row, j) => [...row].forEach((ch, i) => {
        const c = ICON_COLORS[ch];
        if (c) px.push([x + i, iy + j, c]);
      }));
      x += ICON_W + ICON_GAP;
    }
    for (const ch of item.text) {
      const g = GLYPHS[ch];
      if (!g) continue;
      g.forEach((row, j) => [...row].forEach((bit, i) => { if (bit === '1') rect(x + i * NUM_SCALE, top + j * NUM_SCALE, NUM_SCALE, NUM_SCALE, item.color); }));
      x += g[0].length * NUM_SCALE + NUM_GAP;
    }
  });
  return px;
}

export { GLYPH_H };

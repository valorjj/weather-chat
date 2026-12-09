import type { KmaPrecip, KmaSky, KmaSnapshot } from '../protocol';

/**
 * 광장 전광판 도트 그림 (ADR-050/052). 외부 폰트·이미지 없이 5x7 숫자 비트맵과 8x8 아이콘을 코드로 정의하고,
 * 순수 함수로 [x, y, 색] 목록을 만든다. Phaser 쪽(PlazaScene)은 이 목록을 CanvasTexture에 그리기만 한다.
 */

export const BILLBOARD_W = 48; // 3칸
export const BILLBOARD_H = 16; // 1칸

export type Px = [x: number, y: number, color: string];

export type BillboardIcon = 'sun' | 'partly' | 'cloud' | 'rain' | 'snow' | 'thermo' | 'none';

export interface BillboardFrame {
  icon: BillboardIcon;
  /** 표시할 글자: 숫자·'-'·'°' */
  text: string;
  /** 글자색 */
  color: string;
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

/** 전광판이 번갈아 보여 줄 화면. 실황이 없거나 지연(stale)이면 '--°' 한 장 */
export function billboardFrames(kma: KmaSnapshot | null | undefined): BillboardFrame[] {
  if (!kma || kma.stale || kma.temp_c === null) return [{ icon: 'none', text: '--°', color: COLORS.off }];
  const frames: BillboardFrame[] = [{ icon: billboardIcon(kma.precip, kma.sky), text: deg(kma.temp_c), color: COLORS.temp }];
  if (kma.feels_like_c !== null && Math.round(kma.feels_like_c) !== Math.round(kma.temp_c)) {
    frames.push({ icon: 'thermo', text: deg(kma.feels_like_c), color: COLORS.feel });
  }
  return frames;
}

/** 한 화면을 [x, y, 색] 픽셀 목록으로 만든다 (패널 BILLBOARD_W x BILLBOARD_H) */
export function renderBillboard(frame: BillboardFrame): Px[] {
  const px: Px[] = [];
  const rect = (x: number, y: number, w: number, h: number, c: string): void => {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) px.push([x + i, y + j, c]);
  };
  rect(0, 0, BILLBOARD_W, BILLBOARD_H, COLORS.frame);
  rect(1, 1, BILLBOARD_W - 2, 1, COLORS.frameHi); // 윗변 하이라이트
  rect(2, 2, BILLBOARD_W - 4, BILLBOARD_H - 4, COLORS.bg);

  const icon = frame.icon === 'none' ? null : ICONS[frame.icon];
  if (icon) {
    icon.forEach((row, j) => [...row].forEach((ch, i) => {
      const c = ICON_COLORS[ch];
      if (c) px.push([6 + i, 4 + j, c]);
    }));
  }
  // 글자: 아이콘 오른쪽 영역(x 16~45)에서 가운데 정렬
  const w = textWidth(frame.text);
  let x = 16 + Math.floor((30 - w) / 2);
  for (const ch of frame.text) {
    const g = GLYPHS[ch];
    if (!g) continue;
    g.forEach((row, j) => [...row].forEach((bit, i) => { if (bit === '1') px.push([x + i, 4 + j, frame.color]); }));
    x += g[0].length + 1;
  }
  return px;
}

export { GLYPH_H };

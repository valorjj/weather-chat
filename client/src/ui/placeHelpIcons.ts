import { bitmapCanvas } from './pixelDraw';
import type { HelpIconKey } from './placeHelpModel';

/** 장소 안내 창의 8x8 도트 아이콘(코드로 그림, 기존 PALETTE 글자: W 흰·G 회·B 파랑·Y 노랑·R 빨강·T 청회·k 먹) */
const ROWS: Record<HelpIconKey | 'help', string[]> = {
  office: [
    '.WWWWWW.',
    '.WBWBWW.',
    '.WWWWWW.',
    '.WBWBWW.',
    '.WWWWWW.',
    '.WBWBWW.',
    '.WWkkWW.',
    'GGGGGGGG',
  ],
  subway: [
    '.TTTTTT.',
    'TBBBBBBT',
    'TBBBBBBT',
    'TTTTTTTT',
    'TYTTTTYT',
    'TTTTTTTT',
    '.GG..GG.',
    'G......G',
  ],
  house: [
    '...RR...',
    '..RRRR..',
    '.RRRRRR.',
    'RRRRRRRR',
    '.WWWWWW.',
    '.WWkkWW.',
    '.WWkkWW.',
    '.WWWWWW.',
  ],
  cloud: [
    '..GGG...',
    '.GGGGG..',
    'GGGGGGGG',
    'GGGGGGGG',
    '.GGGGGG.',
    '.B..B..B',
    '..B..B..',
    '........',
  ],
  bubble: [
    '.WWWWWW.',
    'WWWWWWWW',
    'WkWkWkWW',
    'WWWWWWWW',
    '.WWWWWW.',
    '..WW....',
    '.W......',
    '........',
  ],
  pin: [
    '..RRRR..',
    '.RRRRRR.',
    '.RRWWRR.',
    '.RRWWRR.',
    '.RRRRRR.',
    '..RRRR..',
    '...RR...',
    '...R....',
  ],
  // (?) 버튼 글리프: 버튼 바탕이 호박색이라 먹색 물음표만 그린다
  help: [
    '..kkkk..',
    '.kk..kk.',
    '.....kk.',
    '....kk..',
    '...kk...',
    '...kk...',
    '........',
    '...kk...',
  ],
};

export function helpIconCanvas(key: HelpIconKey | 'help', scale: number): HTMLCanvasElement {
  return bitmapCanvas(ROWS[key], scale);
}

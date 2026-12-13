/**
 * 쪽지·공감 도장·하트의 도트 그림 (ADR-168). 코드로 그린 16x16 이하 비트맵(PixelLab 안 씀). DOM·Phaser 없음.
 * 글자 하나가 한 칸. '.' 은 투명. 그리는 쪽(ui/notePaint.ts)이 canvas 로 바꾼다.
 */
export type Rows = readonly string[];

/** 바닥에 접어 둔 작은 종이(16x16). 접힌 줄과 작은 도장 점, 아래 그림자 */
export const NOTE_ROWS: Rows = [
  '................',
  '................',
  '................',
  '................',
  '................',
  '..kkkkkkkkkkk...',
  '..kfpppppppsk...',
  '..kpppppppppk...',
  '..ksssrssssak...',
  '..kpppppppppk...',
  '..kpppppppppk...',
  '..kppppppppsk...',
  '..kkkkkkkkkkk...',
  '...hhhhhhhhhh...',
  '................',
  '................',
];

/** 종이 색: 남의 쪽지는 크림색, 내 쪽지는 살구색 */
export const NOTE_PALETTE: Record<'other' | 'mine', Record<string, string>> = {
  other: { k: '#4a3f36', p: '#f5efe0', f: '#ffffff', s: '#d9ceb4', r: '#d96a6a', a: '#d9ceb4', h: 'rgba(0,0,0,0.22)' },
  mine: { k: '#5a3a2a', p: '#ffd9a6', f: '#fff0d6', s: '#e8b676', r: '#d96a6a', a: '#e8b676', h: 'rgba(0,0,0,0.22)' },
};

/** 공감해요 도장(12x12): 나무 손잡이·빨간 몸통·잉크 판 */
export const STAMP_ROWS: Rows = [
  '....kkkk....',
  '...kHHHHk...',
  '...kHhHHk...',
  '....kHHk....',
  '..kkkkkkkk..',
  '..kRrRRRRk..',
  '..kRRRRRRk..',
  '.kkkkkkkkkk.',
  '.kPPPPPPPPk.',
  '.kkkkkkkkkk.',
  '............',
  '............',
];
export const STAMP_PALETTE: Record<string, string> = { k: '#3a2a24', H: '#c98a4b', h: '#e8b778', R: '#e0524f', r: '#ff9a94', P: '#a63d4a' };

/** 하트(7x6) */
export const HEART_ROWS: Rows = [
  '.kk.kk.',
  'kLRkRRk',
  'kRRRRRk',
  '.kRRRk.',
  '..kRk..',
  '...k...',
];
export const HEART_PALETTE: Record<string, string> = { k: '#4a1f2a', R: '#ff5d7a', L: '#ffc2cf' };

/** 3x5 숫자와 '+' */
const GLYPHS: Record<string, Rows> = {
  '0': ['111', '101', '101', '101', '111'],
  '1': ['010', '110', '010', '010', '111'],
  '2': ['111', '001', '111', '100', '111'],
  '3': ['111', '001', '111', '001', '111'],
  '4': ['101', '101', '111', '001', '001'],
  '5': ['111', '100', '111', '001', '111'],
  '6': ['111', '100', '111', '101', '111'],
  '7': ['111', '001', '010', '010', '010'],
  '8': ['111', '101', '111', '101', '111'],
  '9': ['111', '101', '111', '001', '111'],
  '+': ['000', '010', '111', '010', '000'],
};

export type Pixels = (string | null)[][];

const rowsToPixels = (rows: Rows, palette: Record<string, string>): Pixels =>
  rows.map((r) => Array.from(r, (c) => (c === '.' ? null : palette[c] ?? null)));

export const notePixels = (mine: boolean): Pixels => rowsToPixels(NOTE_ROWS, NOTE_PALETTE[mine ? 'mine' : 'other']);
export const stampPixels = (): Pixels => rowsToPixels(STAMP_ROWS, STAMP_PALETTE);
export const heartPixels = (): Pixels => rowsToPixels(HEART_ROWS, HEART_PALETTE);

const DIGIT = '#ffffff';
const OUTLINE = '#2a1820';

/**
 * 맵 위 '하트+숫자' 표(예 ♥3): 하트, 한 칸, 3x5 숫자들을 한 줄로 놓고 둘레에 1칸 어두운 테두리를 두른다.
 * 숫자가 아닌 글자는 건너뛴다(text 는 heartText 가 준 값만 온다).
 */
export function labelPixels(text: string): Pixels {
  const glyphs = Array.from(text).map((c) => GLYPHS[c]).filter((g): g is Rows => g !== undefined);
  const digitsW = glyphs.length ? glyphs.length * 4 - 1 : 0;
  const inner = 7 + (glyphs.length ? 1 : 0) + digitsW;
  const w = inner + 2;
  const h = 6 + 2;
  const grid: Pixels = Array.from({ length: h }, () => Array<string | null>(w).fill(null));
  const heart = heartPixels();
  heart.forEach((row, y) => row.forEach((c, x) => { if (c) grid[y + 1]![x + 1] = c; }));
  let ox = 1 + 7 + 1;
  for (const g of glyphs) {
    g.forEach((row, y) => Array.from(row).forEach((c, x) => { if (c === '1') grid[y + 1 + 1]![ox + x] = DIGIT; }));
    ox += 4;
  }
  const out = grid.map((r) => r.slice());
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (grid[y]![x]) continue;
      const near = grid[y - 1]?.[x] || grid[y + 1]?.[x] || grid[y]?.[x - 1] || grid[y]?.[x + 1];
      if (near) out[y]![x] = OUTLINE;
    }
  }
  return out;
}

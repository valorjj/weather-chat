import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';

// 꾸미기(ADR-073) 옷 레이어 에셋: 크레딧 없이 도는 결정적 검사. 화면 적용 코드는 아직 없으므로 manifest는 쓰지 않는다.
const assetsDir = resolve(__dirname, '../../public/assets');
const script = resolve(__dirname, '../../../tools/build_wardrobe_pixellab.py');

const FW = 16;
const FH = 32;
const COLS = 7;
const ROWS = 4;

/** 제작된 옷 전체(09-wardrobe 표 순서). 새 옷을 만들면 한 줄 추가한다(성별 한쪽만 있는 옷은 그 성별만). */
const CLOTHES: { key: string; part: 'top' | 'bottom' | 'hat' | 'bag'; kinds: ('m' | 'f')[] }[] = [
  { key: 'top_suit', part: 'top', kinds: ['m', 'f'] },
  { key: 'top_blazer', part: 'top', kinds: ['f'] },
  { key: 'top_hoodie', part: 'top', kinds: ['m', 'f'] },
  { key: 'top_track', part: 'top', kinds: ['m', 'f'] },
  { key: 'top_padding', part: 'top', kinds: ['m', 'f'] },
  { key: 'top_coat', part: 'top', kinds: ['m', 'f'] },
  { key: 'top_tshirt', part: 'top', kinds: ['m', 'f'] },
  { key: 'bottom_slacks', part: 'bottom', kinds: ['m', 'f'] },
  { key: 'bottom_jogger', part: 'bottom', kinds: ['m', 'f'] },
  { key: 'bottom_skirt', part: 'bottom', kinds: ['f'] },
  { key: 'bottom_shorts', part: 'bottom', kinds: ['m'] },
  { key: 'hat_cap', part: 'hat', kinds: ['m', 'f'] },
  { key: 'hat_beanie', part: 'hat', kinds: ['m', 'f'] },
  { key: 'hat_bucket', part: 'hat', kinds: ['m', 'f'] },
  { key: 'hat_earmuff', part: 'hat', kinds: ['m', 'f'] },
  { key: 'hat_fedora', part: 'hat', kinds: ['m', 'f'] },
  { key: 'hat_trapper', part: 'hat', kinds: ['m', 'f'] },
  { key: 'bag_backpack', part: 'bag', kinds: ['m', 'f'] },
  { key: 'bag_cross', part: 'bag', kinds: ['m', 'f'] },
  { key: 'bag_tote', part: 'bag', kinds: ['m', 'f'] },
  { key: 'bag_briefcase', part: 'bag', kinds: ['m', 'f'] },
  { key: 'bag_shopping', part: 'bag', kinds: ['m', 'f'] },
];
/** 걷기 시트에서 코드로 만든 옷(tools/build_office_sit_back.py): PixelLab 빌더 결과와 비교하지 않는다 */
const CODE_MADE = new Set(['top_suit_f']);
const CASES = CLOTHES.flatMap((c) => c.kinds.map((kind) => ({ ...c, kind })));

/** 우리 빌더가 쓰는 8비트 RGBA·필터 0 PNG만 해석한다. */
function decode(file: string): { w: number; h: number; px: Uint8Array } {
  const b = readFileSync(file);
  expect(b[24]).toBe(8); // 비트 깊이
  expect(b[25]).toBe(6); // RGBA
  const w = b.readUInt32BE(16);
  const h = b.readUInt32BE(20);
  const raw = inflateSync(b.subarray(b.indexOf('IDAT') + 4, b.lastIndexOf('IEND') - 8));
  const px = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    expect(raw[y * (w * 4 + 1)]).toBe(0);
    px.set(raw.subarray(y * (w * 4 + 1) + 1, (y + 1) * (w * 4 + 1)), y * w * 4);
  }
  return { w, h, px };
}

const wardrobe = (part: string, key: string, kind: string, sit = false) =>
  join(assetsDir, 'wardrobe', part, `${key}_${kind}${sit ? '_sit' : ''}.png`);

/** 한 칸의 불투명 좌표 집합. */
function frameOpaque(img: { w: number; px: Uint8Array }, col: number, row: number): Set<number> {
  const s = new Set<number>();
  for (let y = 0; y < FH; y++) {
    for (let x = 0; x < FW; x++) {
      if (img.px[((row * FH + y) * img.w + col * FW + x) * 4 + 3] > 0) s.add(y * FW + x);
    }
  }
  return s;
}

/** 몸 실루엣의 가로·세로 범위를 사방 `r`칸 넓힌 사각형(몸 창). 레이어는 이 안에만 있어야 한다(손에 든 가방이 몸에서 흔들려도 3칸 안). */
function bodyWindow(body: Set<number>, r: number): { x0: number; x1: number; y0: number; y1: number } {
  const xs = [...body].map((i) => i % FW);
  const ys = [...body].map((i) => Math.floor(i / FW));
  return { x0: Math.min(...xs) - r, x1: Math.max(...xs) + r, y0: Math.min(...ys) - r, y1: Math.max(...ys) + r };
}

const inWindow = (w: ReturnType<typeof bodyWindow>, i: number) => {
  const x = i % FW;
  const y = Math.floor(i / FW);
  return x >= w.x0 && x <= w.x1 && y >= w.y0 && y <= w.y1;
};

describe.each(CASES)('wardrobe $key ($kind)', ({ key, part, kind }) => {
  const sheet = decode(wardrobe(part, key, kind));
  const sit = decode(wardrobe(part, key, kind, true));
  const body = decode(join(assetsDir, 'characters', `${kind}_0.png`));
  const bodySit = decode(join(assetsDir, 'characters', `${kind}_0_sit.png`));

  it('sheet is 112x128 and the sit frame is 16x32', () => {
    expect([sheet.w, sheet.h]).toEqual([FW * COLS, FH * ROWS]);
    expect([sit.w, sit.h]).toEqual([FW, FH]);
  });

  it('has a transparent background with hard alpha (0 or 255) and layer pixels only', () => {
    for (const img of [sheet, sit]) {
      let opaque = 0;
      for (let i = 0; i < img.w * img.h; i++) {
        const a = img.px[i * 4 + 3];
        expect(a === 0 || a === 255).toBe(true);
        if (a) opaque++;
      }
      expect(opaque).toBeGreaterThan(0);
      expect(opaque / (img.w * img.h)).toBeLessThan(0.3); // 몸까지 통째로 들어 있으면 이 값을 넘는다
    }
  });

  it('draws something in every frame (4 directions x idle+walk 6)', () => {
    for (let row = 0; row < ROWS; row++) {
      for (let col = 0; col < COLS; col++) {
        expect(frameOpaque(sheet, col, row).size, `row ${row} col ${col}`).toBeGreaterThan(0);
      }
    }
  });

  it('stays inside the body window (body bounding box + 3px) in every frame', () => {
    for (let row = 0; row < ROWS; row++) {
      for (let col = 0; col < COLS; col++) {
        const win = bodyWindow(frameOpaque(body, col, row), 3);
        for (const i of frameOpaque(sheet, col, row)) expect(inWindow(win, i), `row ${row} col ${col} px ${i}`).toBe(true);
      }
    }
    const winSit = bodyWindow(frameOpaque(bodySit, 0, 0), 3);
    for (const i of frameOpaque(sit, 0, 0)) expect(inWindow(winSit, i), `sit px ${i}`).toBe(true);
  });
});

describe('wardrobe builder', () => {
  it('rebuilds byte-identical layer files from the stored raw responses (no credits)', () => {
    const dir = mkdtempSync(join(tmpdir(), 'wc-ward-'));
    execFileSync('python3', [script, 'build', '--out', dir]);
    for (const { key, part, kind } of CASES) {
      if (CODE_MADE.has(`${key}_${kind}`)) continue; // 코드로 칠해 만든 옷(PixelLab 원본 없음): tools/build_office_sit_back.py 가 만든다
      for (const sit of [false, true]) {
        const name = `${key}_${kind}${sit ? '_sit' : ''}.png`;
        const built = readFileSync(join(dir, part, name));
        expect(built.equals(readFileSync(wardrobe(part, key, kind, sit))), name).toBe(true);
      }
    }
  }, 60_000); // 순수 Python으로 PNG를 다시 만들어 CI 러너에서는 5초를 넘긴다
});

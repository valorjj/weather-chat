import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { CHARACTER, CHARACTER_KINDS, characterUrl, type CharacterKind } from './manifest';

const assetsDir = resolve(__dirname, '../../public/assets');
const script = resolve(__dirname, '../../../tools/build_character_pixellab.py');

/** 우리 빌더가 쓰는 8비트 RGBA·필터 0 PNG만 해석한다. */
function decode(file: string): { w: number; h: number; px: Uint8Array } {
  const b = readFileSync(file);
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

const sheet = (v: number, kind: CharacterKind = 'm') => decode(join(assetsDir, characterUrl(kind, v).replace('/assets/', '')));

describe.each(CHARACTER_KINDS)('character sheets (%s)', (kind) => {
  it('has 8 sheets of 112x128', () => {
    for (let v = 0; v < CHARACTER.variants; v++) {
      const s = sheet(v, kind);
      expect([s.w, s.h]).toEqual([112, 128]);
    }
  });

  it('draws the person in the lower part of each frame, feet at the bottom', () => {
    const { w, px } = sheet(0, kind);
    const alpha = (x: number, y: number) => px[(y * w + x) * 4 + 3];
    for (let row = 0; row < 4; row++) {
      for (let col = 0; col < CHARACTER.columns; col++) {
        const ox = col * CHARACTER.frameWidth;
        const oy = row * CHARACTER.frameHeight;
        let top = -1;
        let bottom = -1;
        for (let y = 0; y < CHARACTER.frameHeight; y++) {
          for (let x = 0; x < CHARACTER.frameWidth; x++) {
            if (alpha(ox + x, oy + y) > 0) {
              if (top < 0) top = y;
              bottom = y;
            }
          }
        }
        expect(top).toBeGreaterThanOrEqual(CHARACTER.headTop);
        expect(bottom).toBeGreaterThanOrEqual(CHARACTER.frameHeight - 4); // 발은 하단 1px 위, 걷기 중 들린 발은 최대 2px 더 위
      }
    }
  });

  it('variants differ in colour only (same silhouette)', () => {
    const base = sheet(0, kind);
    const sil = (s: typeof base) => Array.from({ length: s.w * s.h }, (_, i) => s.px[i * 4 + 3]).join(',');
    const colours = new Set<string>();
    for (let v = 0; v < CHARACTER.variants; v++) {
      const s = sheet(v, kind);
      expect(sil(s)).toBe(sil(base));
      colours.add(Buffer.from(s.px).toString('hex'));
    }
    expect(colours.size).toBe(CHARACTER.variants);
  });
});

describe('character builder', () => {
  it('output is deterministic and matches the committed sheets (both kinds)', () => {
    const dir = mkdtempSync(join(tmpdir(), 'wc-char-'));
    execFileSync('python3', [script, dir]);
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER.variants; v++) {
        const name = `${kind}_${v}.png`;
        expect(readFileSync(join(dir, name)).equals(readFileSync(join(assetsDir, 'characters', name)))).toBe(true);
      }
    }
  });
});

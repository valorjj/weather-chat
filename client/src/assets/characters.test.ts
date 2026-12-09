import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { inflateSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { CHARACTER, characterUrl } from './manifest';

const assetsDir = resolve(__dirname, '../../public/assets');
const script = resolve(__dirname, '../../../tools/build_character_tinytown.py');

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

const sheet = (v: number) => decode(join(assetsDir, characterUrl(v).replace('/assets/', '')));

describe('character sheets', () => {
  it('has 8 sheets of 48x128', () => {
    for (let v = 0; v < CHARACTER.variants; v++) {
      const s = sheet(v);
      expect([s.w, s.h]).toEqual([48, 128]);
    }
  });

  it('draws the person in the lower part of each frame, feet at the bottom', () => {
    const { w, px } = sheet(0);
    const alpha = (x: number, y: number) => px[(y * w + x) * 4 + 3];
    for (let row = 0; row < 4; row++) {
      for (let col = 0; col < 3; col++) {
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
        expect(bottom).toBeGreaterThanOrEqual(CHARACTER.frameHeight - 2);
      }
    }
  });

  it('variants differ in colour only (same silhouette)', () => {
    const base = sheet(0);
    const sil = (s: typeof base) => Array.from({ length: s.w * s.h }, (_, i) => s.px[i * 4 + 3]).join(',');
    const colours = new Set<string>();
    for (let v = 0; v < CHARACTER.variants; v++) {
      const s = sheet(v);
      expect(sil(s)).toBe(sil(base));
      colours.add(Buffer.from(s.px).toString('hex'));
    }
    expect(colours.size).toBe(CHARACTER.variants);
  });

  it('builder output is deterministic and matches the committed sheets', () => {
    const dir = mkdtempSync(join(tmpdir(), 'wc-char-'));
    execFileSync('python3', [script, dir]);
    for (let v = 0; v < CHARACTER.variants; v++) {
      const name = `character_${v}.png`;
      expect(readFileSync(join(dir, name)).equals(readFileSync(join(assetsDir, 'characters', name)))).toBe(true);
    }
  });
});

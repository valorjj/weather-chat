import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { CHARACTER, CHARACTER_KINDS, MAP, characterUrl, PROP_FILES, PROP_ORDER, STAND_URL, TILESET } from './manifest';

const clientDir = resolve(__dirname, '../..');
const assetsDir = join(clientDir, 'public/assets');
const script = resolve(clientDir, '../tools/gen_placeholder_assets.py');

function pngSize(path: string): [number, number] {
  const b = readFileSync(path);
  expect(b.subarray(1, 4).toString()).toBe('PNG');
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}

function hashTree(dir: string): string {
  const h = createHash('sha256');
  const walk = (d: string) => {
    for (const name of readdirSync(d).sort()) {
      const p = join(d, name);
      if (statSync(p).isDirectory()) walk(p);
      else h.update(p.slice(dir.length)).update(readFileSync(p));
    }
  };
  walk(dir);
  return h.digest('hex');
}

const rel = (url: string) => join(assetsDir, url.replace('/assets/', ''));

describe('placeholder assets', () => {
  it('generator output is deterministic', () => {
    execFileSync('python3', [script]);
    const a = hashTree(assetsDir);
    execFileSync('python3', [script]);
    expect(hashTree(assetsDir)).toBe(a);
  });

  it('PNG sizes match the manifest', () => {
    expect(CHARACTER.variants).toBe(8);
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER.variants; v++) {
        expect(pngSize(rel(characterUrl(kind, v)))).toEqual([CHARACTER.frameWidth * CHARACTER.columns, CHARACTER.frameHeight * 4]);
      }
    }
    expect(pngSize(rel(TILESET.url))[1]).toBe(16);
    expect(pngSize(rel(TILESET.url))[0] % 16).toBe(0);
    for (const p of PROP_ORDER) {
      expect(pngSize(join(assetsDir, 'props', PROP_FILES[p]))).toEqual([16, 16]);
    }
    expect(pngSize(rel(STAND_URL))).toEqual([16, 16]);
    expect(PROP_ORDER).toHaveLength(6);
  });

  it('map has the required layers and objects', () => {
    const map = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    expect([map.width, map.height, map.tilewidth, map.tileheight]).toEqual([30, 20, 16, 16]);
    expect(map.layers.map((l: { name: string }) => l.name)).toEqual(['ground', 'collision', 'objects', 'decor']);
    expect(map.layers[0].data).toHaveLength(600);
    expect(map.layers[1].data).toHaveLength(600);
    const objs: { type: string; name: string; x: number; y: number }[] = map.layers[2].objects;
    const count = (t: string) => objs.filter((o) => o.type === t).length;
    expect(count('spawn')).toBe(8);
    expect(count('board')).toBe(1);
    expect(count('prop_stand')).toBe(6);
    expect(objs.filter((o) => o.type === 'prop_stand').map((o) => o.name).sort())
      .toEqual(Object.keys(PROP_FILES).sort());
    const collision: number[] = map.layers[1].data;
    for (const o of objs) {
      expect(o.x % 16).toBe(0);
      expect(o.y % 16).toBe(0);
      if (o.type === 'spawn') expect(collision[(o.y / 16) * 30 + o.x / 16]).toBe(0);
    }
  });
});

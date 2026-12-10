import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { DECOR_NAMES, STATION_CROSS_VARIANTS, decorUrl, mapKeyOfPlace, mapUrlOfPlace, variantDecorNames, CHARACTER, CHARACTER_KINDS, MAP, characterUrl, PROP_FILES, PROP_ORDER, TILESET } from './manifest';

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
    // 연출 위치 오브젝트(ADR-088)는 픽셀 단위라 16의 배수가 아니어도 된다. 칸 단위 오브젝트만 격자를 검사한다
    expect(count('billboard')).toBe(1);
    expect(count('bus_lane')).toBe(2);
    expect(count('crosswalk')).toBe(1);
    expect(count('taxi_bay')).toBe(1);
    const PIXEL_TYPES = ['billboard', 'bus_lane', 'crosswalk', 'taxi_bay', 'place_sign'];
    for (const o of objs.filter((q) => !PIXEL_TYPES.includes(q.type))) {
      expect(o.x % 16).toBe(0);
      expect(o.y % 16).toBe(0);
      if (o.type === 'spawn') expect(collision[(o.y / 16) * 30 + o.x / 16]).toBe(0);
    }
  });

  it('decor_image objects match decor files and block their base', () => {
    const map = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    const collision: number[] = map.layers[1].data;
    const decors: { name: string; x: number; y: number; width: number; height: number }[] =
      map.layers[2].objects.filter((o: { type: string }) => o.type === 'decor_image');
    expect(decors.length).toBeGreaterThan(0);
    for (const o of decors) {
      expect((DECOR_NAMES as readonly string[]).includes(o.name)).toBe(true);
      expect(pngSize(rel(decorUrl(o.name as (typeof DECOR_NAMES)[number])))).toEqual([o.width, o.height]);
      expect(o.x + o.width).toBeLessThanOrEqual(480);
      expect(o.y + o.height).toBeLessThanOrEqual(320);
      if (o.name === 'foot_strip') continue; // 바닥에 깔리는 띠: 충돌 없음 (ADR-054)
      // 그림 맨 아래 줄은 통과 불가
      const by = (o.y + o.height) / 16 - 1;
      for (let x = o.x / 16; x < (o.x + o.width) / 16; x++) expect(collision[by * 30 + x]).not.toBe(0);
    }
    // 거리 외벽(0~3행)과 차도(횡단보도 제외)는 통과 불가, 횡단보도는 통과 가능
    for (let x = 0; x < 30; x++) for (let y = 0; y < 4; y++) expect(collision[y * 30 + x]).not.toBe(0);
    expect(collision[14 * 30 + 5]).not.toBe(0);
    for (let y = 12; y <= 16; y++) expect(collision[y * 30 + 14]).toBe(0);
  });

  it('station_cross variant maps share the stage and use their own street images (ADR-100)', () => {
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    for (let v = 0; v < STATION_CROSS_VARIANTS; v++) {
      const place = { template: 'station_cross', variant: v };
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
      expect(map.layers[0].data).toEqual(base.layers[0].data); // 바닥은 모든 변형이 같다
      const suffix = v === 0 ? '' : `_v${v}`;
      const names: string[] = map.layers[2].objects.filter((o: { type: string }) => o.type === 'decor_image').map((o: { name: string }) => o.name);
      expect(names).toContain(`street_row${suffix}`);
      expect(names).toContain(`foot_strip${suffix}`);
      for (const n of variantDecorNames(place)) expect(pngSize(rel(decorUrl(n)))).toEqual(n.startsWith('street_row') ? [480, 64] : [480, 16]);
    }
  });

  it('map keys fall back to the Gangnam map for missing or unknown variants', () => {
    expect(mapKeyOfPlace(undefined)).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ variant: 0 })).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ template: 'station_cross', variant: 3 })).toBe('station_cross_v3');
    expect(mapKeyOfPlace({ template: 'station_cross', variant: 99 })).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ template: 'riverside_park', variant: 2 })).toBe('gangnam_plaza');
    expect(variantDecorNames({ variant: 0 })).toEqual([]);
    expect(variantDecorNames({ variant: 2 })).toEqual(['street_row_v2', 'foot_strip_v2']);
  });
});

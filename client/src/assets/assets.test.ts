import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ANIMAL, CAT_ROW, PIGEON_ROW, catSheetUrl, ALLEY_MARKET_VARIANTS, DECOR_NAMES, HANOK_OLD_TOWN_VARIANTS, RIVERSIDE_PARK_VARIANTS, STATION_CROSS_VARIANTS, TILESETS, familyOfPlace, isDecorName, isGroundDecor, decorUrl, mapKeyOfPlace, mapUrlOfPlace, variantDecorNames, CHARACTER, CHARACTER_KINDS, MAP, characterUrl, PROP_FILES, PROP_ORDER, TILESET } from './manifest';

import { CBD_COMMON_DECOR, MODERN_CBD_VARIANTS } from './manifest';
import { gridFromGids } from '../game/grid';
import { findPath } from '../game/pathfind';
import { benchBaseTiles, canSitAt, northSeatTiles, seatTileFor } from '../game/sit';
import { OFFICE_COMMON_DECOR, OFFICE_FLOOR_VARIANTS, OFFICE_SUIT_LAYERS, characterSitBackUrl, wardrobeUrl, CHARACTER_VARIANTS } from './manifest';
import { parseMapFeatures } from '../game/mapFeatures';
import { windowPieces } from '../game/officeWindows';

const clientDir = resolve(__dirname, '../..');
const assetsDir = join(clientDir, 'public/assets');
const script = resolve(clientDir, '../tools/gen_placeholder_assets.py');
const alleyScript = resolve(clientDir, '../tools/build_alley_market.py');
const euljiroScript = resolve(clientDir, '../tools/build_euljiro.py');
const parkScript = resolve(clientDir, '../tools/build_riverside_park.py');
const subwayScript = resolve(clientDir, '../tools/build_subway_platform.py');
const hanokScript = resolve(clientDir, '../tools/build_hanok_old_town.py');
const cbdScript = resolve(clientDir, '../tools/build_modern_cbd.py');
const officeScript = resolve(clientDir, '../tools/build_office_floor.py');
const officeSitScript = resolve(clientDir, '../tools/build_office_sit_back.py');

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

describe('광장 동물 시트 (T58)', () => {
  it('PNG 크기가 매니페스트(칸 크기 x 열 4 x 행 수)와 같다', () => {
    const cat = [ANIMAL.cat.frameWidth * ANIMAL.cols, ANIMAL.cat.frameHeight * (Object.keys(CAT_ROW).length + 3)]; // 걷기 4방향 + 서기 + 앉기·자기·그루밍
    for (const coat of ANIMAL.cat.coats) expect(pngSize(rel(catSheetUrl(coat)))).toEqual(cat);
    expect(pngSize(rel(ANIMAL.pigeon.url))).toEqual([ANIMAL.pigeon.frameWidth * ANIMAL.cols, ANIMAL.pigeon.frameHeight * 7]);
    expect(Math.max(...Object.values(PIGEON_ROW).flatMap((v) => (typeof v === 'number' ? [v] : Object.values(v))))).toBe(6);
    expect(Math.max(...Object.values(CAT_ROW).flatMap((v) => (typeof v === 'number' ? [v] : Object.values(v))))).toBe(7);
    expect(ANIMAL.cat.coats).toHaveLength(3);
  });
});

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

  it('station_cross: 화분 나무·가로수 없음, 쇠 벤치만 신호등에서 2칸 이상 (ADR-132·133)', () => {
    expect(pngSize(rel(decorUrl('bench_metal')))).toEqual([64, 16]);
    for (let v = 0; v < STATION_CROSS_VARIANTS; v++) {
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'station_cross', variant: v })), 'utf8'));
      const decors: { name: string; x: number; y: number; width: number; height: number }[] =
        map.layers[2].objects.filter((o: { type: string }) => o.type === 'decor_image');
      expect(decors.filter((o) => o.name === 'planter_tree' || o.name === 'street_tree')).toHaveLength(0);
      expect(decors.filter((o) => o.name === 'bench')).toHaveLength(0);
      const benches = decors.filter((o) => o.name === 'bench_metal');
      expect(benches).toHaveLength(2);
      for (const b of benches) {
        const bx0 = b.x / 16, bx1 = bx0 + b.width / 16 - 1, by0 = b.y / 16, by1 = by0 + 1; // 앉는 칸 한 줄 포함
        for (const s of decors.filter((o) => o.name === 'traffic_light')) {
          const sx = s.x / 16, sy0 = s.y / 16, sy1 = sy0 + s.height / 16 - 1;
          const gap = Math.max(bx0 - sx, sx - bx1, by0 - sy1, sy0 - by1) - 1;
          expect(gap).toBeGreaterThanOrEqual(2);
        }
      }
    }
  });

  it('map keys fall back to the Gangnam map for missing or unknown variants', () => {
    expect(mapKeyOfPlace(undefined)).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ variant: 0 })).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ template: 'station_cross', variant: 3 })).toBe('station_cross_v3');
    expect(mapKeyOfPlace({ template: 'station_cross', variant: 99 })).toBe('gangnam_plaza');
    expect(mapKeyOfPlace({ template: 'riverside_park', variant: 2 })).toBe('riverside_park_v2');
    expect(mapKeyOfPlace({ template: 'riverside_park', variant: 99 })).toBe('riverside_park_v0');
    expect(mapKeyOfPlace({ template: 'no_such_template', variant: 2 })).toBe('gangnam_plaza');
    expect(variantDecorNames({ variant: 0 })).toEqual([]);
    expect(variantDecorNames({ variant: 2 })).toEqual(['street_row_v2', 'foot_strip_v2']);
  });

  it('alley_market tool output is deterministic (R12)', () => {
    const files = ['tiles/alley_tiles.png', 'decor/alley_row_v0.png', 'decor/alley_walls.png', 'maps/alley_market_v2.json'].map((f) => join(assetsDir, f));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [alleyScript]);
    const a = sum();
    execFileSync('python3', [alleyScript]);
    expect(sum()).toBe(a);
  });

  it('euljiro (alley_market variant 3) tool output is deterministic and wired (T70, ADR-147)', () => {
    const files = ['decor/alley_row_v3.png', 'decor/alley_glow_v3.png', 'decor/eul_table.png', 'decor/eul_crates.png', 'maps/alley_market_v3.json'].map((f) => join(assetsDir, f));
    files.push(resolve(clientDir, 'src/game/eulNight.ts'));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [euljiroScript]);
    const a = sum();
    execFileSync('python3', [euljiroScript]);
    expect(sum()).toBe(a);
    expect(ALLEY_MARKET_VARIANTS).toBe(4);
    const names = variantDecorNames({ template: 'alley_market', variant: 3 });
    expect(names).toEqual(expect.arrayContaining(['alley_row_v3', 'alley_glow_v3', 'eul_table', 'eul_crates']));
    // 기존 골목 변형은 을지로 전용 그림을 불러오지 않는다
    for (const v of [0, 1, 2]) expect(variantDecorNames({ template: 'alley_market', variant: v }).filter((n) => n.startsWith('eul_') || n === 'alley_glow_v3')).toEqual([]);
    expect(pngSize(rel(decorUrl('alley_row_v3')))).toEqual([480, 64]);
    expect(pngSize(rel(decorUrl('alley_glow_v3')))).toEqual([480, 64]);
    expect(pngSize(rel(decorUrl('eul_table')))).toEqual([64, 32]);
    const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'alley_market', variant: 3 })), 'utf8'));
    const tables = map.layers[2].objects.filter((o: { name: string }) => o.name === 'eul_table');
    expect(tables).toHaveLength(2);
  });

  it('alley_market maps: own tileset, no road features, same stage slots as Gangnam, decor files match (R12, ADR-088·109)', () => {
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    const slotOf = (m: { layers: { objects?: { type: string; x: number; y: number; width: number; height: number }[] }[] }, t: string) =>
      m.layers[2].objects!.filter((o) => o.type === t).map((o) => [o.x, o.y, o.width, o.height]);
    expect(pngSize(rel(TILESETS.alley.url))).toEqual([112, 16]);
    for (let v = 0; v < ALLEY_MARKET_VARIANTS; v++) {
      const place = { template: 'alley_market', variant: v };
      expect(mapKeyOfPlace(place)).toBe(`alley_market_v${v}`);
      expect(familyOfPlace(place)).toBe('alley');
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
      expect(map.tilesets[0].name).toBe(TILESETS.alley.name);
      expect(map.tilesets[0].image).toBe('../tiles/alley_tiles.png');
      const gids = new Set<number>(map.layers[0].data);
      expect(Math.max(...gids)).toBeLessThanOrEqual(7);
      const objs: { type: string; name: string; x: number; y: number; width: number; height: number }[] = map.layers[2].objects;
      for (const t of ['bus_lane', 'crosswalk', 'taxi_bay']) expect(objs.filter((o) => o.type === t)).toHaveLength(0);
      for (const n of ['taxi', 'taxi_sign', 'traffic_light', 'bus_stop']) expect(objs.filter((o) => o.name === n)).toHaveLength(0);
      expect(slotOf(map, 'billboard')).toEqual(slotOf(base, 'billboard'));
      expect(slotOf(map, 'place_sign')).toEqual(slotOf(base, 'place_sign'));
      expect(objs.filter((o) => o.type === 'spawn')).toHaveLength(8);
      expect(objs.filter((o) => o.type === 'prop_stand')).toHaveLength(6);
      const collision: number[] = map.layers[1].data;
      const decors = objs.filter((o) => o.type === 'decor_image');
      expect(decors.map((o) => o.name)).toContain(`alley_row_v${v}`);
      for (const o of decors) {
        expect(isDecorName(o.name)).toBe(true);
        expect(pngSize(join(assetsDir, 'decor', `${o.name}.png`))).toEqual([o.width, o.height]);
        if (isGroundDecor(o.name) || o.name.startsWith('alley_row')) continue;
        const by = (o.y + o.height) / 16 - 1;
        for (let x = o.x / 16; x < (o.x + o.width) / 16; x++) expect(collision[by * 30 + x]).not.toBe(0);
      }
      for (const n of variantDecorNames(place)) expect(pngSize(rel(decorUrl(n)))[0]).toBeGreaterThan(0);
    }
    expect(variantDecorNames({ template: 'alley_market', variant: 1 })).toContain('alley_row_v1');
    expect(mapKeyOfPlace({ template: 'alley_market', variant: 99 })).toBe('alley_market_v0');
    expect(familyOfPlace({ template: 'station_cross' })).toBe('station');
  });
  it('riverside_park tool output is deterministic (R14)', () => {
    const files = ['tiles/park_tiles.png', 'decor/park_far_v0.png', 'decor/park_far_v2.png', 'decor/park_gym_walker.png', 'maps/riverside_park_v1.json'].map((f) => join(assetsDir, f));
    files.push(resolve(clientDir, 'src/game/parkFarWindows.ts'));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [parkScript]);
    const a = sum();
    execFileSync('python3', [parkScript]);
    expect(sum()).toBe(a);
  });

  it('riverside_park maps: own tileset, no road features, same stage slots as Gangnam, water and bank blocked, decor files match (R14, ADR-088·112)', () => {
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    const slotOf = (m: { layers: { objects?: { type: string; x: number; y: number; width: number; height: number }[] }[] }, t: string) =>
      m.layers[2].objects!.filter((o) => o.type === t).map((o) => [o.x, o.y, o.width, o.height]);
    const tiles = pngSize(rel(TILESETS.park.url));
    expect(tiles[1]).toBe(16);
    for (let v = 0; v < RIVERSIDE_PARK_VARIANTS; v++) {
      const place = { template: 'riverside_park', variant: v };
      expect(mapKeyOfPlace(place)).toBe(`riverside_park_v${v}`);
      expect(familyOfPlace(place)).toBe('park');
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
      expect(map.tilesets[0].name).toBe(TILESETS.park.name);
      expect(map.tilesets[0].image).toBe('../tiles/park_tiles.png');
      expect(map.tilesets[0].imagewidth).toBe(tiles[0]);
      expect(Math.max(...(map.layers[0].data as number[]))).toBeLessThanOrEqual(tiles[0] / 16);
      const objs: { type: string; name: string; x: number; y: number; width: number; height: number }[] = map.layers[2].objects;
      for (const t of ['bus_lane', 'crosswalk', 'taxi_bay']) expect(objs.filter((o) => o.type === t)).toHaveLength(0);
      for (const n of ['taxi', 'taxi_sign', 'traffic_light', 'bus_stop']) expect(objs.filter((o) => o.name === n)).toHaveLength(0);
      expect(slotOf(map, 'billboard')).toEqual(slotOf(base, 'billboard'));
      expect(slotOf(map, 'place_sign')).toEqual(slotOf(base, 'place_sign'));
      expect(objs.filter((o) => o.type === 'spawn')).toHaveLength(8);
      expect(objs.filter((o) => o.type === 'prop_stand')).toHaveLength(6);
      const collision: number[] = map.layers[1].data;
      for (let x = 0; x < 30; x++) for (let y = 0; y < 5; y++) expect(collision[y * 30 + x]).not.toBe(0); // 원경 물(0~3행)·강둑(4행)
      const decors = objs.filter((o) => o.type === 'decor_image');
      expect(decors.map((o) => o.name)).toContain(`park_far_v${v}`);
      for (const o of decors) {
        expect(isDecorName(o.name)).toBe(true);
        expect(pngSize(join(assetsDir, 'decor', `${o.name}.png`))).toEqual([o.width, o.height]);
        if (isGroundDecor(o.name) || o.name.startsWith('park_far')) continue;
        const by = (o.y + o.height) / 16 - 1;
        let blocked = 0;
        for (let x = o.x / 16; x < (o.x + o.width) / 16; x++) if (collision[by * 30 + x] !== 0) blocked++;
        expect(blocked).toBeGreaterThan(0); // 밑동 줄에 막는 칸이 있다
      }
      for (const n of variantDecorNames(place)) expect(pngSize(rel(decorUrl(n)))[0]).toBeGreaterThan(0);
      expect(new Set(map.layers[0].data as number[]).size).toBeGreaterThanOrEqual(6); // 잔디·흙·자전거길·가장자리 타일을 섞어 쓴다
    }
    expect(variantDecorNames({ template: 'riverside_park', variant: 1 })).toContain('park_far_v1');
    expect(familyOfPlace({ template: 'alley_market' })).toBe('alley');
  });
});

describe('hanok_old_town 템플릿 (T68, ADR-141·142)', () => {
  it('tool output is deterministic', () => {
    const files = ['tiles/hanok_tiles.png', 'decor/hanok_wall_v1.png', 'decor/hanok_glow_v2.png', 'decor/hanok_ground_v0.png', 'decor/hanok_lantern.png', 'decor/bench_stone.png', 'maps/hanok_old_town_v2.json'].map((f) => join(assetsDir, f));
    files.push(resolve(clientDir, 'src/game/hanokNight.ts'));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [hanokScript]);
    const a = sum();
    execFileSync('python3', [hanokScript]);
    expect(sum()).toBe(a);
  });

  it('manifest: hanok 계열·변형 3개·변형별 외벽·밤 덧그림·바닥 그림을 불러온다', () => {
    expect(HANOK_OLD_TOWN_VARIANTS).toBe(3);
    for (let v = 0; v < 3; v++) {
      const place = { template: 'hanok_old_town', variant: v };
      expect(mapKeyOfPlace(place)).toBe(`hanok_old_town_v${v}`);
      expect(familyOfPlace(place)).toBe('hanok');
      const names = variantDecorNames(place);
      expect(names).toEqual(expect.arrayContaining(['hanok_lantern', 'hanok_haetae', 'hanok_pine_l', 'hanok_pine_s', 'hanok_jars', 'bench_stone', `hanok_wall_v${v}`, `hanok_glow_v${v}`, `hanok_ground_v${v}`]));
      expect(names).toHaveLength(9);
      for (const n of names) expect(pngSize(rel(decorUrl(n)))[0]).toBeGreaterThan(0);
      expect(pngSize(rel(decorUrl(`hanok_wall_v${v}` as never)))).toEqual([480, 64]);
      expect(pngSize(rel(decorUrl(`hanok_glow_v${v}` as never)))).toEqual([480, 80]);
      expect(pngSize(rel(decorUrl(`hanok_ground_v${v}` as never)))).toEqual([480, 256]);
    }
    expect(mapKeyOfPlace({ template: 'hanok_old_town', variant: 99 })).toBe('hanok_old_town_v0');
    expect(isGroundDecor('hanok_ground_v1')).toBe(true);
    expect(isGroundDecor('hanok_wall_v1')).toBe(false);
    expect(isDecorName('bench_stone')).toBe(true);
    expect(TILESETS.hanok.key).toBe('tiles_hanok');
    expect(pngSize(rel(TILESETS.hanok.url))).toEqual([48, 16]);
  });

  it('maps: own tileset, same ground in every variant, no road features, same stage slots as Gangnam, walls blocked, decor files match', () => {
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    const slotOf = (m: { layers: { objects?: { type: string; x: number; y: number; width: number; height: number }[] }[] }, t: string) =>
      m.layers[2].objects!.filter((o) => o.type === t).map((o) => [o.x, o.y, o.width, o.height]);
    const ground0 = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'hanok_old_town', variant: 0 })), 'utf8')).layers[0].data;
    for (let v = 0; v < HANOK_OLD_TOWN_VARIANTS; v++) {
      const place = { template: 'hanok_old_town', variant: v };
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
      expect(map.tilesets[0].name).toBe(TILESETS.hanok.name);
      expect(map.tilesets[0].image).toBe('../tiles/hanok_tiles.png');
      expect(map.layers[0].data).toEqual(ground0); // 같은 계열 안에서 바닥 레이어는 바꾸지 않으니 변형끼리 같다
      expect(Math.max(...(map.layers[0].data as number[]))).toBeLessThanOrEqual(3);
      const objs: { type: string; name: string; x: number; y: number; width: number; height: number }[] = map.layers[2].objects;
      for (const t of ['bus_lane', 'crosswalk', 'taxi_bay']) expect(objs.filter((o) => o.type === t)).toHaveLength(0);
      for (const n of ['taxi', 'taxi_sign', 'traffic_light', 'bus_stop']) expect(objs.filter((o) => o.name === n)).toHaveLength(0);
      expect(slotOf(map, 'billboard')).toEqual(slotOf(base, 'billboard'));
      expect(slotOf(map, 'place_sign')).toEqual(slotOf(base, 'place_sign'));
      expect(objs.filter((o) => o.type === 'spawn')).toHaveLength(8);
      expect(objs.filter((o) => o.type === 'prop_stand')).toHaveLength(6);
      const collision: number[] = map.layers[1].data;
      for (let x = 0; x < 30; x++) for (let y = 0; y < 5; y++) expect(collision[y * 30 + x]).not.toBe(0); // 외벽 띠(0~3행)·담 밑(4행)
      for (let y = 0; y < 20; y++) { expect(collision[y * 30]).not.toBe(0); expect(collision[y * 30 + 29]).not.toBe(0); }
      const decors = objs.filter((o) => o.type === 'decor_image');
      expect(decors.map((o) => o.name)).toEqual(expect.arrayContaining([`hanok_wall_v${v}`, `hanok_ground_v${v}`, 'bench_stone']));
      for (const o of decors) {
        expect(isDecorName(o.name)).toBe(true);
        expect(pngSize(join(assetsDir, 'decor', `${o.name}.png`))).toEqual([o.width, o.height]);
        if (isGroundDecor(o.name) || o.name.startsWith('hanok_wall')) continue;
        const by = (o.y + o.height) / 16 - 1;
        let blocked = 0;
        for (let x = o.x / 16; x < (o.x + o.width) / 16; x++) if (collision[by * 30 + x] !== 0) blocked++;
        expect(blocked).toBeGreaterThan(0); // 밑동 줄에 막는 칸이 있다
      }
      // 돌 벤치 앞(앉는) 칸은 비어 있다
      for (const b of decors.filter((o) => o.name === 'bench_stone')) {
        const seatY = (b.y + b.height) / 16;
        for (let x = b.x / 16; x < (b.x + b.width) / 16; x++) expect(collision[seatY * 30 + x]).toBe(0);
      }
    }
  });
});

describe('hanok_old_town 길찾기·앉기 (T68)', () => {
  it('스폰에서 모든 돌 벤치의 앉는 칸까지 걸어가고(클라이언트 BFS), 앉는 칸에서 앉을 수 있다. 외벽 띠로는 못 들어간다', () => {
    for (let v = 0; v < HANOK_OLD_TOWN_VARIANTS; v++) {
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'hanok_old_town', variant: v })), 'utf8'));
      const gids: number[][] = [];
      for (let y = 0; y < 20; y++) gids.push((map.layers[1].data as number[]).slice(y * 30, y * 30 + 30));
      const grid = gridFromGids(gids);
      const objs = map.layers[2].objects as { type: string; x: number; y: number; width?: number; height?: number; name?: string }[];
      const spawns = objs.filter((o) => o.type === 'spawn').map((o) => ({ x: o.x / 16, y: o.y / 16 }));
      const benches = benchBaseTiles(objs, 16);
      expect(benches.length).toBeGreaterThanOrEqual(4);
      for (const b of benches) {
        const seat = seatTileFor(b);
        expect(grid.blocked(b.x, b.y)).toBe(true);
        expect(canSitAt(benches, seat.x, seat.y)).toBe(true);
        for (const sp of spawns) expect(findPath(grid, sp, seat).length > 0 || (sp.x === seat.x && sp.y === seat.y)).toBe(true);
      }
      for (const sp of spawns) for (const wall of [{ x: 13, y: 2 }, { x: 13, y: 4 }, { x: 0, y: 10 }, { x: 29, y: 10 }]) expect(findPath(grid, sp, wall)).toEqual([]);
    }
  });
});

describe('subway_platform 템플릿 (R18, ADR-120·122)', () => {
  it('tool output is deterministic', () => {
    const files = ['tiles/subway_tiles.png', 'decor/subway_shell.png', 'maps/subway_platform_v0.json'].map((f) => join(assetsDir, f));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [subwayScript]);
    const a = sum();
    execFileSync('python3', [subwayScript]);
    expect(sum()).toBe(a);
  });

  it('manifest: 지하철역은 subway 계열·변형 0 하나·껍데기 그림 하나를 쓴다', () => {
    const place = { template: 'subway_platform', variant: 0 };
    expect(mapKeyOfPlace(place)).toBe('subway_platform_v0');
    expect(mapKeyOfPlace({ template: 'subway_platform', variant: 5 })).toBe('subway_platform_v0');
    expect(familyOfPlace(place)).toBe('subway');
    expect(variantDecorNames(place)).toEqual(['subway_shell']);
    expect(isDecorName('subway_shell') && isGroundDecor('subway_shell')).toBe(true);
    expect(pngSize(rel(decorUrl('subway_shell')))).toEqual([480, 320]);
  });

  it('map: own tileset, no road features, same stage slots, six benches, board only at the base row, shell matches', () => {
    const place = { template: 'subway_platform', variant: 0 };
    const tiles = pngSize(rel(TILESETS.subway.url));
    expect(tiles).toEqual([96, 16]);
    const map = JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
    expect(map.tilesets[0].name).toBe(TILESETS.subway.name);
    expect(map.tilesets[0].image).toBe('../tiles/subway_tiles.png');
    expect(Math.max(...(map.layers[0].data as number[]))).toBeLessThanOrEqual(6);
    expect(Math.min(...(map.layers[0].data as number[]))).toBeGreaterThanOrEqual(1);
    const objs: { type: string; name: string; x: number; y: number; width: number; height: number }[] = map.layers[2].objects;
    for (const t of ['bus_lane', 'crosswalk', 'taxi_bay']) expect(objs.filter((o) => o.type === t)).toHaveLength(0);
    expect(objs.filter((o) => o.type === 'decor_image').map((o) => o.name).sort()).toEqual(['bench', 'bench', 'bench', 'bench', 'bench', 'bench', 'subway_shell', 'trash_bin', 'vending']);
    for (const o of objs.filter((q) => q.type === 'decor_image')) {
      expect(isDecorName(o.name)).toBe(true);
      expect(pngSize(join(assetsDir, 'decor', `${o.name}.png`))).toEqual([o.width, o.height]);
    }
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    const bill = (m: { layers: { objects?: { type: string; x: number; y: number; width: number; height: number }[] }[] }) => m.layers[2].objects!.filter((o) => o.type === 'billboard').map((o) => [o.x, o.y, o.width, o.height]);
    expect(bill(map)).toEqual(bill(base));
  });
});

describe('modern_cbd 템플릿 (T69, ADR-144)', () => {
  it('tool output is deterministic', () => {
    const files = ['tiles/cbd_tiles.png', 'decor/cbd_wall_v0.png', 'decor/cbd_wall_v2.png', 'decor/cbd_ground_v1.png', 'decor/cbd_sculpture.png', 'maps/modern_cbd_v1.json'].map((f) => join(assetsDir, f));
    files.push(resolve(clientDir, 'src/game/cbdWindows.ts'));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [cbdScript]);
    const a = sum();
    execFileSync('python3', [cbdScript]);
    expect(sum()).toBe(a);
  });

  it('manifest: cbd 계열·변형 3개·변형별 외벽(480x64)·바닥 그림(480x256)을 불러온다', () => {
    expect(MODERN_CBD_VARIANTS).toBe(3);
    for (let v = 0; v < 3; v++) {
      const place = { template: 'modern_cbd', variant: v };
      expect(mapKeyOfPlace(place)).toBe(`modern_cbd_v${v}`);
      expect(familyOfPlace(place)).toBe('cbd');
      const names = variantDecorNames(place);
      expect(names).toEqual([...CBD_COMMON_DECOR, `cbd_wall_v${v}`, `cbd_ground_v${v}`]);
      for (const n of names) expect(pngSize(rel(decorUrl(n)))[0]).toBeGreaterThan(0);
      expect(pngSize(rel(decorUrl(`cbd_wall_v${v}` as never)))).toEqual([480, 64]);
      expect(pngSize(rel(decorUrl(`cbd_ground_v${v}` as never)))).toEqual([480, 256]);
    }
    expect(mapKeyOfPlace({ template: 'modern_cbd', variant: 99 })).toBe('modern_cbd_v0');
    expect(isGroundDecor('cbd_ground_v1')).toBe(true);
    expect(isGroundDecor('cbd_wall_v1')).toBe(false);
    expect(isDecorName('cbd_kiosk') && isDecorName('cbd_wall_v2')).toBe(true);
    expect(TILESETS.cbd.key).toBe('tiles_cbd');
    const tiles = pngSize(rel(TILESETS.cbd.url));
    expect(tiles[1]).toBe(16);
    expect(tiles[0]).toBeLessThanOrEqual(16 * 24); // 화강석 타일만(너무 넓은 텍스처를 피한다)
  });

  it('maps: own tileset, same ground in every variant, same stage slots as Gangnam (B stands under the road), walls blocked, decor files match', () => {
    const base = JSON.parse(readFileSync(rel(MAP.url), 'utf8'));
    type Obj = { type: string; name: string; x: number; y: number; width: number; height: number; properties?: { name: string; value: number }[] };
    const slotOf = (objs: Obj[], t: string) => objs.filter((o) => o.type === t).map((o) => [o.x, o.y, o.width, o.height]);
    const ground0 = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'modern_cbd', variant: 0 })), 'utf8')).layers[0].data;
    for (let v = 0; v < MODERN_CBD_VARIANTS; v++) {
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'modern_cbd', variant: v })), 'utf8'));
      expect(map.tilesets[0].name).toBe(TILESETS.cbd.name);
      expect(map.tilesets[0].image).toBe('../tiles/cbd_tiles.png');
      expect(map.layers[0].data).toEqual(ground0); // 같은 계열 안에서 바닥 레이어를 바꾸지 않으니 변형끼리 같다
      expect(Math.max(...(map.layers[0].data as number[]))).toBeLessThanOrEqual(pngSize(rel(TILESETS.cbd.url))[0] / 16);
      const objs: Obj[] = map.layers[2].objects;
      for (const t of ['billboard', 'place_sign', 'spawn']) expect(slotOf(objs, t)).toEqual(slotOf(base.layers[2].objects, t));
      expect(objs.filter((o) => o.type === 'prop_stand')).toHaveLength(6);
      expect(objs.filter((o) => ['crosswalk', 'taxi_bay'].includes(o.type) || ['taxi', 'taxi_sign', 'traffic_light'].includes(o.name))).toHaveLength(0);
      expect(objs.filter((o) => o.type === 'bus_lane')).toHaveLength(v === 1 ? 1 : 0); // 위쪽 차도는 B(변형 1)에만
      const collision: number[] = map.layers[1].data;
      for (let x = 0; x < 30; x++) for (let y = 0; y < (v === 1 ? 7 : 5); y++) expect(collision[y * 30 + x]).not.toBe(0); // 외벽(0~4행), B 차도(5~6행)
      for (let y = 0; y < 20; y++) { expect(collision[y * 30]).not.toBe(0); expect(collision[y * 30 + 29]).not.toBe(0); }
      const decors = objs.filter((o) => o.type === 'decor_image');
      expect(decors.map((o) => o.name)).toEqual(expect.arrayContaining([`cbd_wall_v${v}`, `cbd_ground_v${v}`, 'bench_metal']));
      for (const o of decors) {
        expect(isDecorName(o.name)).toBe(true);
        expect(pngSize(join(assetsDir, 'decor', `${o.name}.png`))).toEqual([o.width, o.height]);
        if (isGroundDecor(o.name) || o.name.startsWith('cbd_wall') || o.name.startsWith('cbd_tree')) continue;
        const by = Math.floor((o.y + o.height - 1) / 16); // 가로수는 화단 뒤에 서서 밑동 칸을 화단이 막는다
        let blocked = 0;
        for (let x = Math.floor(o.x / 16); x < (o.x + o.width) / 16; x++) if (collision[by * 30 + x] !== 0) blocked++;
        expect(blocked).toBeGreaterThan(0); // 밑동 줄에 막는 칸이 있다
      }
      // 벤치 앞(앉는) 칸은 비어 있다
      for (const b of decors.filter((o) => o.name === 'bench_metal' || o.name === 'bus_stop')) {
        const seatY = (b.y + b.height) / 16;
        for (let x = b.x / 16; x < (b.x + b.width) / 16; x++) expect(collision[seatY * 30 + x]).toBe(0);
      }
    }
  });

  it('B 위쪽 차도 차선은 traffic.ts 가 읽는 규칙(서쪽 진행·택시 섞임)이고 A·C 는 차량이 없다', async () => {
    const { parseMapFeatures } = await import('../game/mapFeatures');
    for (let v = 0; v < 3; v++) {
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'modern_cbd', variant: v })), 'utf8'));
      const f = parseMapFeatures(map.layers[2].objects);
      expect(f.crosswalk).toBeNull();
      expect(f.taxiBay).toBeNull();
      expect(f.placeSign).not.toBeNull();
      if (v === 1) expect(f.lanes).toEqual([{ y: 80, dir: -1, speed: 34, gapMs: [6000, 12000], taxiEvery: 3 }]);
      else expect(f.lanes).toEqual([]);
    }
  });
});

describe('modern_cbd 길찾기·앉기 (T69)', () => {
  it('스폰에서 모든 벤치(쇠 벤치·셔틀 정류장 의자)의 앉는 칸까지 걸어가고, 앉는 칸에서 앉을 수 있다. 외벽·B 차도로는 못 들어간다', () => {
    for (let v = 0; v < MODERN_CBD_VARIANTS; v++) {
      const map = JSON.parse(readFileSync(rel(mapUrlOfPlace({ template: 'modern_cbd', variant: v })), 'utf8'));
      const gids: number[][] = [];
      for (let y = 0; y < 20; y++) gids.push((map.layers[1].data as number[]).slice(y * 30, y * 30 + 30));
      const grid = gridFromGids(gids);
      const objs = map.layers[2].objects as { type: string; x: number; y: number; width?: number; height?: number; name?: string }[];
      const spawns = objs.filter((o) => o.type === 'spawn').map((o) => ({ x: o.x / 16, y: o.y / 16 }));
      const benches = benchBaseTiles(objs, 16);
      expect(benches).toHaveLength(v === 1 ? 8 : 12);
      for (const b of benches) {
        const seat = seatTileFor(b);
        expect(grid.blocked(b.x, b.y)).toBe(true);
        expect(canSitAt(benches, seat.x, seat.y)).toBe(true);
        for (const sp of spawns) expect(findPath(grid, sp, seat).length > 0 || (sp.x === seat.x && sp.y === seat.y)).toBe(true);
      }
      const walls = [{ x: 13, y: 2 }, { x: 13, y: 4 }, { x: 0, y: 10 }, { x: 29, y: 10 }, ...(v === 1 ? [{ x: 13, y: 5 }, { x: 13, y: 6 }] : [])];
      for (const sp of spawns) for (const wall of walls) expect(findPath(grid, sp, wall)).toEqual([]);
    }
  });
});

describe('office_floor 템플릿 (T74, ADR-151·153·154)', () => {
  const place = { template: 'office_floor', variant: 0 };
  const mapOf = () => JSON.parse(readFileSync(rel(mapUrlOfPlace(place)), 'utf8'));
  type Obj = { type: string; name: string; x: number; y: number; width: number; height: number };

  it('tool output is deterministic', () => {
    const files = ['tiles/office_tiles.png', 'decor/office_wall.png', 'decor/office_ground.png', 'decor/office_glow.png', 'decor/office_seat.png', 'decor/office_meet.png', 'maps/office_floor_v0.json',
      'characters/m_0_sit_n.png', 'characters/f_7_sit_n.png', 'wardrobe/top/top_suit_f.png', 'wardrobe/top/top_suit_f_sit.png', 'wardrobe/top/top_suit_m_sit_n.png', 'wardrobe/bottom/bottom_slacks_f_sit_n.png'].map((f) => join(assetsDir, f));
    const sum = () => createHash('sha256').update(Buffer.concat(files.map((f) => readFileSync(f)))).digest('hex');
    execFileSync('python3', [officeScript]);
    execFileSync('python3', [officeSitScript]);
    const a = sum();
    execFileSync('python3', [officeScript]);
    execFileSync('python3', [officeSitScript]);
    expect(sum()).toBe(a);
  });

  it('manifest: office 계열·변형 1개·전용 그림 목록·바닥 그림은 깔린다', () => {
    expect(OFFICE_FLOOR_VARIANTS).toBe(1);
    expect(mapKeyOfPlace(place)).toBe('office_floor_v0');
    expect(mapKeyOfPlace({ template: 'office_floor', variant: 9 })).toBe('office_floor_v0');
    expect(familyOfPlace(place)).toBe('office');
    expect(TILESETS.office.key).toBe('tiles_office');
    expect(pngSize(rel(TILESETS.office.url))).toEqual([48, 16]);
    const names = variantDecorNames(place);
    expect(names).toEqual([...OFFICE_COMMON_DECOR]);
    for (const n of names) expect(isDecorName(n), n).toBe(true);
    expect(pngSize(rel(decorUrl('office_wall')))).toEqual([480, 80]);
    expect(pngSize(rel(decorUrl('office_ground')))).toEqual([480, 240]);
    expect(pngSize(rel(decorUrl('office_glow')))).toEqual([480, 320]);
    for (const n of names) {
      const [w, h] = pngSize(rel(decorUrl(n)));
      expect(w % 16 === 0 && h % 16 === 0, `${n} ${w}x${h} 는 16의 배수`).toBe(true);
    }
    expect(isGroundDecor('office_ground')).toBe(true);
    expect(isGroundDecor('office_wall')).toBe(false);
  });

  it('map: 규격·타일셋·앉는 칸 15 이상(뒤를 보는 책상·회의 테이블 + 소파)·통창 1개·이름판·전광판 슬롯', () => {
    const map = mapOf();
    expect([map.width, map.height]).toEqual([30, 20]);
    expect(map.tilesets[0].name).toBe(TILESETS.office.name);
    expect(map.tilesets[0].image).toBe('../tiles/office_tiles.png');
    expect(Math.max(...(map.layers[0].data as number[]))).toBeLessThanOrEqual(3);
    const objs: Obj[] = map.layers[2].objects;
    const benches = benchBaseTiles(objs, 16);
    expect(benches.length).toBeGreaterThanOrEqual(15);
    const north = northSeatTiles(objs, 16);
    expect(north).toHaveLength(15 + 4); // 책상 15 + 회의 테이블 4. 소파 3칸은 정면
    expect(benches.length - north.length).toBe(3);
    for (const t of north) expect(canSitAt(benches, t.x, t.y)).toBe(true);
    expect(objs.filter((o) => o.type === 'billboard').map((o) => [o.x, o.y, o.width, o.height])).toEqual([[362, 2, 116, 36]]);
    expect(objs.filter((o) => o.type === 'place_sign').map((o) => [o.x, o.y, o.width, o.height])).toEqual([[152, 0, 176, 66]]);
    expect(objs.filter((o) => o.type === 'window')).toHaveLength(1);
    for (const o of objs.filter((q) => q.type === 'decor_image')) expect(isDecorName(o.name), o.name).toBe(true);
  });

  it('통창 영역(이름판·전광판 슬롯 제외)은 벽(y<80) 안에 있고 바닥에는 비·눈·밤 톤이 닿지 않는다', () => {
    const f = parseMapFeatures(mapOf().layers[2].objects);
    const pieces = windowPieces(f.windows, [f.placeSign, f.billboard]);
    expect(pieces.length).toBeGreaterThan(0);
    for (const p of pieces) expect(p.y + p.h).toBeLessThanOrEqual(80);
  });

  it('collision: 벽 5행·좌우 기둥 막힘, 모든 앉는 decor 밑동 막힘 + 앉는 칸 걸을 수 있음, 스폰에서 모든 앉는 칸에 걸어 닿는다', () => {
    const map = mapOf();
    const grid = gridFromGids((() => { const rows: number[][] = []; for (let y = 0; y < 20; y++) rows.push(map.layers[1].data.slice(y * 30, y * 30 + 30)); return rows; })());
    const objs: Obj[] = map.layers[2].objects;
    for (let x = 0; x < 30; x++) for (let y = 0; y < 5; y++) expect(grid.blocked(x, y)).toBe(true);
    for (let y = 0; y < 20; y++) { expect(grid.blocked(0, y)).toBe(true); expect(grid.blocked(29, y)).toBe(true); }
    const spawns = objs.filter((o) => o.type === 'spawn').map((o) => ({ x: o.x / 16, y: o.y / 16 }));
    expect(spawns.length).toBeGreaterThanOrEqual(8);
    for (const sp of spawns) expect(grid.blocked(sp.x, sp.y)).toBe(false);
    for (const b of benchBaseTiles(objs, 16)) {
      expect(grid.blocked(b.x, b.y)).toBe(true);
      const seat = seatTileFor(b);
      expect(grid.blocked(seat.x, seat.y)).toBe(false);
      expect(findPath(grid, spawns[0], seat).length, `seat ${seat.x},${seat.y}`).toBeGreaterThan(0);
    }
  });

  it('뒷모습 앉은 그림(_sit_n)은 캐릭터 16종·정장 옷 레이어(상·하의, 남녀)에 모두 있고 16x32 이며, 여자 정장 상의 시트·앉은 그림이 있다', () => {
    for (const kind of CHARACTER_KINDS) {
      for (let v = 0; v < CHARACTER_VARIANTS; v++) expect(pngSize(rel(characterSitBackUrl(kind, v)))).toEqual([16, 32]);
      for (const [part, key] of OFFICE_SUIT_LAYERS) {
        expect(pngSize(rel(wardrobeUrl(part, key, kind, 'back')))).toEqual([16, 32]);
        expect(pngSize(rel(wardrobeUrl(part, key, kind)))).toEqual([112, 128]);
        expect(pngSize(rel(wardrobeUrl(part, key, kind, true)))).toEqual([16, 32]);
      }
    }
  });
});

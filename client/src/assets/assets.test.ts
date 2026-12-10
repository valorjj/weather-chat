import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ANIMAL, CAT_ROW, PIGEON_ROW, catSheetUrl, ALLEY_MARKET_VARIANTS, DECOR_NAMES, RIVERSIDE_PARK_VARIANTS, STATION_CROSS_VARIANTS, TILESETS, familyOfPlace, isDecorName, isGroundDecor, decorUrl, mapKeyOfPlace, mapUrlOfPlace, variantDecorNames, CHARACTER, CHARACTER_KINDS, MAP, characterUrl, PROP_FILES, PROP_ORDER, TILESET } from './manifest';

const clientDir = resolve(__dirname, '../..');
const assetsDir = join(clientDir, 'public/assets');
const script = resolve(clientDir, '../tools/gen_placeholder_assets.py');
const alleyScript = resolve(clientDir, '../tools/build_alley_market.py');
const parkScript = resolve(clientDir, '../tools/build_riverside_park.py');
const subwayScript = resolve(clientDir, '../tools/build_subway_platform.py');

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

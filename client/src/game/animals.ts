/**
 * 광장 동물(비둘기·고양이)의 순수 규칙(T58, ADR-131 2단계). Phaser·DOM 없음.
 * 동물은 클라이언트에서만 돌고 서버와 동기화하지 않는다. 다만 같은 장소·같은 시간대에는 비슷한 모습이 되도록
 * 장소 id와 시간대(3시간 단위)로 시드를 정해 마리 수·고양이 유무·털색을 결정적으로 뽑는다.
 */
import type { PrecipFx } from './weather';
import type { Grid, Tile } from './pathfind';
import type { Rect, TiledObj } from './mapFeatures';

export type AnimalFamily = 'station' | 'alley' | 'park' | 'subway' | 'hanok' | 'cbd';

/** 도망 판정 거리(칸). 캐릭터가 이 안으로 오면 비둘기가 난다 */
export const FLEE_TILES = 2.2;
/** 밤으로 보는 TodFx.light 기준(0~1). 이보다 밝은 불빛이 켜져 있으면 밤이다 */
export const NIGHT_LIGHT = 0.5;
/** 승강장에 고양이가 있을 확률 / 지상에 고양이가 있을 확률 */
export const CAT_CHANCE = { subway: 0.7, ground: 0.5 } as const;
export const PIGEON_RANGE = { min: 2, max: 4 } as const;

/** FNV-1a 32비트 */
export function hashSeed(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

/** mulberry32: 같은 시드면 같은 수열 */
export function makeRng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const KST_MS = 9 * 3600_000;
const SLOT_MS = 3 * 3600_000;
/** 한국 시각 기준 3시간 단위 번호(같은 시간대에 들어온 사람은 같은 시드) */
export function timeSlot(nowMs: number): number {
  return Math.floor((nowMs + KST_MS) / SLOT_MS);
}

export interface AnimalPlan {
  /** 날씨·시간을 반영하기 전 비둘기 마리 수(지상 2~4, 승강장 0) */
  basePigeons: number;
  /** 고양이가 있나 / 털색 번호(0~2) */
  cat: { coat: number } | null;
}

/** 장소·시간대로 뽑는 기본 구성. 뽑는 순서(비둘기 수 → 고양이 유무 → 털색)는 고정이라 날씨가 바뀌어도 고양이가 바뀌지 않는다 */
export function basePlan(family: AnimalFamily, placeId: string, slot: number): AnimalPlan {
  const rng = makeRng(hashSeed(`${placeId}|${slot}`));
  const pigeons = PIGEON_RANGE.min + Math.floor(rng() * (PIGEON_RANGE.max - PIGEON_RANGE.min + 1));
  const catRoll = rng();
  const coat = Math.floor(rng() * 3);
  const indoor = family === 'subway';
  return {
    basePigeons: indoor ? 0 : pigeons,
    cat: catRoll < (indoor ? CAT_CHANCE.subway : CAT_CHANCE.ground) ? { coat } : null,
  };
}

export interface Conditions { night: boolean; precip: PrecipFx }
export const CALM: Conditions = { night: false, precip: 'none' };

/** 날씨·시간을 반영한 비둘기 마리 수: 밤 0, 비·눈이면 절반(내림, 처마가 없으면 호출한 쪽이 0으로), 승강장 0(실내라 날씨 무관) */
export function pigeonCount(family: AnimalFamily, base: number, c: Conditions): number {
  if (family === 'subway' || c.night) return 0;
  return c.precip !== 'none' ? Math.floor(base / 2) : base;
}

/** 비·눈이 오는가(실내는 항상 아님) */
export const isWet = (family: AnimalFamily, c: Conditions): boolean => family !== 'subway' && c.precip !== 'none';
/** 밤인가(실내는 가로등이 없어 항상 아님) */
export const isNightOutside = (family: AnimalFamily, c: Conditions): boolean => family !== 'subway' && c.night;

/** 움직임 줄이기 설정이면 쉬는 시간을 이만큼 늘려 걷는 빈도를 낮춘다 */
export const REDUCED_REST_SCALE = 2.5;
export function restMs(rng: () => number, minMs: number, maxMs: number, reduced: boolean): number {
  return (minMs + rng() * (maxMs - minMs)) * (reduced ? REDUCED_REST_SCALE : 1);
}

/** 동물(칸 좌표, 소수 가능)이 어느 캐릭터든 FLEE_TILES 이내로 다가왔는가 */
export function shouldFlee(pos: { x: number; y: number }, players: readonly Tile[]): boolean {
  return players.some((p) => Math.hypot(p.x - pos.x, p.y - pos.y) <= FLEE_TILES);
}

/** 걸어 다닐 수 있는 칸: 충돌 없음 + 맵 안 + 제외 구역(횡단보도 등) 밖. 맵 충돌이 스크린도어·차도·건물을 이미 막고 있다 */
export function walkableTiles(grid: Grid, exclude: readonly Rect[], tileSize: number): Tile[] {
  const out: Tile[] = [];
  for (let y = 0; y < grid.rows; y++) {
    for (let x = 0; x < grid.cols; x++) {
      if (grid.blocked(x, y)) continue;
      const px = x * tileSize, py = y * tileSize;
      if (exclude.some((r) => px >= r.x - tileSize && px < r.x + r.w && py >= r.y - tileSize && py < r.y + r.h)) continue;
      out.push({ x, y });
    }
  }
  return out;
}

export interface AnimalSpots {
  /** 처마·정류장·정자·좌판·담 밑 걷기 가능 칸(비·눈 피신처) */
  shelter: Tile[];
  /** 가로등 둘레 2칸 이내 걷기 가능 칸(밤 고양이 활동지) */
  light: Tile[];
  /** 고양이가 올라가 잘 수 있는 벤치 밑동 칸(정류장 의자 제외) */
  benches: Tile[];
  /** 화단 앞(밑동 바로 아래) 걷기 가능 칸: 오피스 지구(modern_cbd) 고양이가 낮에 먼저 가 있는 곳 (T69, ADR-144) */
  beds: Tile[];
}

const SHELTER_NAMES = new Set(['bus_stop', 'alley_stall_red', 'alley_stall_green', 'alley_stall_blue', 'alley_cart', 'park_pavilion']);

/** 맵 decor 오브젝트에서 피신처·가로등·벤치 위치를 뽑는다. 걷기 가능한 칸만 남긴다 */
export function animalSpots(objs: readonly TiledObj[], grid: Grid, tileSize: number): AnimalSpots {
  const shelter = new Map<number, Tile>();
  const light = new Map<number, Tile>();
  const benches: Tile[] = [];
  const beds = new Map<number, Tile>();
  const ok = (x: number, y: number): boolean => x >= 0 && y >= 0 && x < grid.cols && y < grid.rows && !grid.blocked(x, y);
  for (const o of objs) {
    if (o.type !== 'decor_image' || !o.name) continue;
    const x0 = Math.floor((o.x ?? 0) / tileSize);
    const w = Math.max(1, Math.floor((o.width ?? tileSize) / tileSize));
    const h = Math.max(1, Math.floor((o.height ?? tileSize) / tileSize));
    const top = Math.floor((o.y ?? 0) / tileSize);
    const base = top + h - 1;
    if (SHELTER_NAMES.has(o.name)) {
      // 지붕 그림 위쪽 칸에 올라서 보이지 않게 앞줄(밑동 바로 아래)만. 정자는 지붕 아래가 걸을 수 있는 공간이라 전체
      for (let y = o.name === 'park_pavilion' ? top : base + 1; y <= base + 1; y++) for (let x = x0; x < x0 + w; x++) if (ok(x, y)) shelter.set(y * grid.cols + x, { x, y });
    } else if (o.name.startsWith('hanok_wall')) {
      // 담 밑(외벽 띠 바로 아래 걷는 첫 줄, 5행): 처마 아래라 비·눈을 피하는 자리이자 고양이가 먼저 가 있는 곳 (hanok_old_town, ADR-141)
      for (let x = x0; x < x0 + w; x++) if (ok(x, base + 2)) shelter.set((base + 2) * grid.cols + x, { x, y: base + 2 });
    } else if (o.name === 'streetlight' || o.name === 'hanok_lantern') {
      const cx = x0 + Math.floor(w / 2);
      for (let y = base - 2; y <= base + 2; y++) for (let x = cx - 2; x <= cx + 2; x++) if (ok(x, y)) light.set(y * grid.cols + x, { x, y });
    } else if (o.name.startsWith('cbd_planter')) {
      for (let x = x0; x < x0 + w; x++) if (ok(x, base + 1)) beds.set((base + 1) * grid.cols + x, { x, y: base + 1 });
    } else if (o.name === 'bench' || o.name === 'bench_metal' || o.name === 'bench_stone') {
      for (let i = 0; i < w; i++) benches.push({ x: x0 + i, y: base });
    }
  }
  return { shelter: [...shelter.values()], light: [...light.values()], benches, beds: [...beds.values()] };
}

/** 벤치 밑동 칸 위에서 자는 고양이를 내려오게 할 상황인가: 그 벤치 앞(좌석) 칸에 누가 서 있다 */
export function benchNeeded(bench: Tile, players: readonly Tile[]): boolean {
  return players.some((p) => p.x === bench.x && p.y === bench.y + 1);
}

/** 후보 중 시드 난수로 하나(없으면 null) */
export function pickOne<T>(rng: () => number, items: readonly T[]): T | null {
  return items.length ? items[Math.floor(rng() * items.length)] : null;
}

/** 중심 c 에서 칸 거리(맨해튼) maxDist 이내 후보만 */
export function nearTiles(tiles: readonly Tile[], c: Tile, maxDist: number, minDist = 0): Tile[] {
  return tiles.filter((t) => {
    const d = Math.abs(t.x - c.x) + Math.abs(t.y - c.y);
    return d >= minDist && d <= maxDist;
  });
}

/** 고양이가 쉬는 동안 고르는 일(가중치 추첨). 비 오면 피신 웅크리기, 밤이면 가로등 근처 걷기 위주 */
export type CatWish = 'sit' | 'groom' | 'walk' | 'sleep' | 'bench';
export function catWish(rng: () => number, o: { wet: boolean; night: boolean; benchFree: boolean }): CatWish {
  if (o.wet) return 'sleep';
  const w: [CatWish, number][] = o.night
    ? [['sit', 30], ['groom', 20], ['walk', 40], ['sleep', 10]]
    : [['sit', 28], ['groom', 14], ['walk', 28], ['sleep', 14], ['bench', o.benchFree ? 16 : 0]];
  const total = w.reduce((s, [, n]) => s + n, 0);
  let r = rng() * total;
  for (const [k, n] of w) { if ((r -= n) < 0) return k; }
  return 'sit';
}

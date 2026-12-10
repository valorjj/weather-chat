import Phaser from 'phaser';
import { ANIMAL, CAT_ROW, MAP_COLS, PIGEON_ROW, TILE_SIZE, catSheetKey, type CatCoat } from '../assets/manifest';
import { CALM, basePlan, benchNeeded, animalSpots, catWish, isNightOutside, isWet, makeRng, hashSeed, nearTiles, pickOne, pigeonCount, restMs, shouldFlee, timeSlot, walkableTiles, type AnimalFamily, type AnimalSpots, type Conditions } from './animals';
import { findPath, type Grid, type Tile } from './pathfind';
import type { Rect, TiledObj } from './mapFeatures';

/**
 * 광장 동물 연출(T58, ADR-131 2단계): 비둘기(지상만)와 고양이(지상·승강장). 클라이언트 전용이고 서버와 동기화하지 않는다.
 * 순수 규칙(시드·마리 수·도망 거리·날씨/밤 규칙·걷기 칸)은 animals.ts, 여기는 Phaser 스프라이트와 상태 기계만 둔다.
 * 캐릭터와 같은 depth 규칙(발밑 y)을 쓰고, 경로 탐색(BFS)은 쉬는 시간이 끝나 새 행동을 고를 때만 한다.
 * 장소·템플릿이 바뀌면 rebuild()가 스프라이트를 모두 지우고 새로 만든다(애니메이션 정의만 장면에 남는다).
 */

type Facing = 'down' | 'left' | 'right' | 'up';
const W = MAP_COLS * TILE_SIZE;
const T = TILE_SIZE;
const FLY_DEPTH = 95_000; // 건물·캐릭터 위, 날씨 연출(100_000) 아래
const HEART_DEPTH = 150_000;
const FACING_COL: Record<Facing, number> = { down: 0, left: 1, right: 2, up: 3 };
const FEET_X = T / 2;

const feet = (t: Tile): { x: number; y: number } => ({ x: t.x * T + FEET_X, y: t.y * T + T });
const tileOf = (x: number, y: number): Tile => ({ x: Math.floor(x / T), y: Math.floor((y - 1) / T) });
const frac = (x: number, y: number): Tile => ({ x: (x - FEET_X) / T, y: (y - T) / T });

export interface AnimalWorld {
  grid: Grid;
  objs: readonly TiledObj[];
  family: AnimalFamily;
  placeId: string;
  /** 동물이 들어가면 안 되는 구역(횡단보도: 버스가 선다) */
  exclude: readonly Rect[];
}
export interface AnimalHost {
  /** 모든 캐릭터의 칸(나 포함, 앉은 사람 포함) */
  players: () => Tile[];
  conditions: () => Conditions;
  now: () => number;
  lowPower: boolean;
  reduced: boolean;
}

type PigeonState = 'idle' | 'peck' | 'walk' | 'takeoff' | 'away' | 'landing' | 'gone';
interface Pigeon {
  sprite: Phaser.GameObjects.Sprite;
  state: PigeonState;
  x: number; y: number;
  facing: Facing;
  until: number;
  path: Tile[];
  vx: number; vy: number;
  land: { sx: number; sy: number; tx: number; ty: number; t0: number; ms: number } | null;
  rng: () => number;
}

type CatPose = 'sit' | 'groom' | 'stand' | 'sleep' | 'bench' | 'walk';
interface Cat {
  sprite: Phaser.GameObjects.Sprite;
  coat: CatCoat;
  pose: CatPose;
  x: number; y: number;
  facing: Facing;
  until: number;
  path: Tile[];
  /** 걷기를 마치면 할 일: 벤치로 올라가기 / 웅크려 자기 */
  then: 'bench' | 'sleep' | 'sit' | null;
  bench: Tile | null;
  heart: Phaser.GameObjects.Image | null;
  rng: () => number;
}

export class Animals {
  private world: AnimalWorld | null = null;
  private lastWorld: AnimalWorld | null = null;
  /** 개발 확인용: 시드로 뽑은 구성 대신 이 값을 쓴다 */
  private forced: { pigeons?: number; cat?: number | null } | null = null;
  private pigeons: Pigeon[] = [];
  private cat: Cat | null = null;
  private walk: Set<number> = new Set();
  private walkList: Tile[] = [];
  private pathGrid: Grid | null = null;
  private spots: AnimalSpots = { shelter: [], light: [], benches: [], beds: [] };
  private cond: Conditions = CALM;
  private basePigeons = 0;
  private nextProx = 0;

  constructor(private scene: Phaser.Scene, private host: AnimalHost) {
    Animals.makeTextures(scene);
    Animals.makeAnims(scene);
  }

  // ---------------------------------------------------------------- 만들기

  /** 지금 장소의 동물을 지우고 장소·시간대로 다시 만든다 */
  rebuild(world: AnimalWorld | null): void {
    this.clear();
    this.world = world;
    this.lastWorld = world;
    if (!world) return;
    const plan = basePlan(world.family, world.placeId, timeSlot(Date.now()));
    if (this.forced) {
      if (this.forced.pigeons !== undefined) plan.basePigeons = world.family === 'subway' ? 0 : this.forced.pigeons;
      if (this.forced.cat !== undefined) plan.cat = this.forced.cat === null ? null : { coat: this.forced.cat };
    }
    const walkable = walkableTiles(world.grid, world.exclude, T);
    this.walkList = walkable;
    this.walk = new Set(walkable.map((t) => t.y * world.grid.cols + t.x));
    const cols = world.grid.cols;
    this.pathGrid = { cols, rows: world.grid.rows, blocked: (x, y) => !this.walk.has(y * cols + x) };
    this.spots = animalSpots(world.objs, world.grid, T);
    // 피신처·가로등·벤치 위 걷기 가능 칸만(동선 밖 고립 칸은 BFS가 알아서 걸러진다)
    this.cond = this.effective(this.host.conditions());
    const maxPigeons = this.host.lowPower ? Math.min(plan.basePigeons, 3) : plan.basePigeons;
    this.basePigeons = maxPigeons;
    if (walkable.length === 0) return;
    const now = this.host.now();
    for (let i = 0; i < maxPigeons; i++) this.pigeons.push(this.makePigeon(i, now));
    if (plan.cat) this.cat = this.makeCat(plan.cat.coat as 0 | 1 | 2, now);
    this.applyConditions(now, true);
  }

  private effective(c: Conditions): Conditions {
    return this.world?.family === 'subway' ? CALM : c;
  }

  private makePigeon(i: number, now: number): Pigeon {
    const rng = makeRng(hashSeed(`${this.world!.placeId}|pigeon|${i}|${timeSlot(Date.now())}`));
    const t = pickOne(rng, this.walkList)!;
    const p = feet(t);
    const sprite = this.scene.add.sprite(p.x, p.y, ANIMAL.pigeon.key, PIGEON_ROW.stand * ANIMAL.cols + 1).setOrigin(0.5, 1);
    const pg: Pigeon = { sprite, state: 'idle', x: p.x, y: p.y, facing: rng() < 0.5 ? 'left' : 'right', until: now + restMs(rng, 400, 2200, this.host.reduced), path: [], vx: 0, vy: 0, land: null, rng };
    this.pose(pg);
    return pg;
  }

  private makeCat(coatIdx: number, now: number): Cat {
    const coat = ANIMAL.cat.coats[coatIdx];
    const rng = makeRng(hashSeed(`${this.world!.placeId}|cat|${timeSlot(Date.now())}`));
    const start = pickOne(rng, this.catSpawnTiles()) ?? pickOne(rng, this.walkList)!;
    const p = feet(start);
    const sprite = this.scene.add.sprite(p.x, p.y, catSheetKey(coat), CAT_ROW.stand * ANIMAL.cols + 1).setOrigin(0.5, 1);
    const cat: Cat = { sprite, coat, pose: 'sit', x: p.x, y: p.y, facing: rng() < 0.5 ? 'left' : 'right', until: now + restMs(rng, 300, 1800, this.host.reduced), path: [], then: null, bench: null, heart: null, rng };
    this.catPose(cat, 'sit');
    return cat;
  }

  /** 밤에는 가로등 근처, 비 오면 피신처에서 시작한다 */
  private catSpawnTiles(): Tile[] {
    if (this.world && isNightOutside(this.world.family, this.cond) && this.spots.light.length) return this.spots.light;
    if (this.world && isWet(this.world.family, this.cond) && this.spots.shelter.length) return this.spots.shelter;
    if (this.world?.family === 'hanok' && this.spots.shelter.length) return this.spots.shelter; // 한옥 광장 고양이는 담 밑에서 시작한다
    if (this.world?.family === 'cbd' && this.spots.beds.length) return this.spots.beds; // 오피스 광장 고양이는 낮에 화단 앞에서 시작한다(밤·비는 위에서 가로등·피신처)
    return this.walkList;
  }

  // ---------------------------------------------------------------- 갱신

  update(time: number, deltaMs: number): void {
    if (!this.world) return;
    const dt = Math.min(deltaMs, 100) / 1000; // 느린 기기에서도 걷는 속도가 크게 줄지 않게 weatherFx(50ms)보다 넉넉히
    const players = this.host.players();
    const c = this.effective(this.host.conditions());
    if (c.night !== this.cond.night || c.precip !== this.cond.precip) { this.cond = c; this.applyConditions(time, false); }
    const checkProx = time >= this.nextProx;
    if (checkProx) this.nextProx = time + 120;
    for (const p of this.pigeons) this.updatePigeon(p, time, dt, players, checkProx);
    if (this.cat) this.updateCat(this.cat, time, dt, players);
  }

  /** 날씨·밤이 바뀌면 마리 수를 다시 맞춘다 */
  private applyConditions(time: number, initial: boolean): void {
    if (!this.world) return;
    let want = pigeonCount(this.world.family, this.basePigeons, this.cond);
    if (isWet(this.world.family, this.cond) && this.spots.shelter.length === 0) want = 0; // 비를 피할 곳이 없으면 모두 떠난다
    this.pigeons.forEach((p, i) => {
      if (i >= want) {
        if (p.state === 'away') this.hidePigeon(p);
        else if (p.state === 'takeoff') p.until = Infinity;
        else if (p.state !== 'gone') (initial ? this.hidePigeon(p) : this.fleeFrom(p, null, true));
      }
      else if (p.state === 'gone') { p.state = 'away'; p.until = time + (initial ? 0 : 1500 + p.rng() * 3000); }
    });
    const cat = this.cat;
    if (cat) { // 비·밤이 되면 벤치에서 내려온다
      const wet = isWet(this.world.family, this.cond), night = isNightOutside(this.world.family, this.cond);
      if (cat.pose === 'bench' && (wet || night)) this.catGetDown(cat, time);
      else if (!initial) cat.until = Math.min(cat.until, time + 400 + cat.rng() * 800);
    }
  }

  // ---------------------------------------------------------------- 비둘기

  private pose(p: Pigeon): void {
    p.sprite.anims.stop();
    p.sprite.setFlipX(false).setFrame(PIGEON_ROW.stand * ANIMAL.cols + FACING_COL[p.facing]);
  }

  private hidePigeon(p: Pigeon): void {
    p.state = 'gone';
    p.sprite.anims.stop();
    p.sprite.setVisible(false);
  }

  private fleeFrom(p: Pigeon, from: Tile | null, forever = false): void {
    const away = from ? Math.sign(p.x - (from.x * T + FEET_X)) : 0;
    const dir = away !== 0 ? away : p.rng() < 0.5 ? -1 : 1;
    p.state = 'takeoff';
    p.vx = dir * (105 + p.rng() * 30);
    p.vy = -(30 + p.rng() * 20);
    p.path = [];
    p.until = forever ? Infinity : 0;
    p.sprite.setFlipX(dir > 0).setDepth(FLY_DEPTH).anims.play('pg_fly', true);
  }

  private landTarget(p: Pigeon, players: readonly Tile[]): Tile | null {
    const wet = this.world && isWet(this.world.family, this.cond);
    const pool = wet && this.spots.shelter.length ? this.spots.shelter : this.walkList;
    for (let i = 0; i < 8; i++) { // 사람에게서 4칸 이상 떨어진 곳
      const t = pickOne(p.rng, pool);
      if (t && players.every((q) => Math.hypot(q.x - t.x, q.y - t.y) > 4)) return t;
    }
    return pickOne(p.rng, pool);
  }

  private updatePigeon(p: Pigeon, time: number, dt: number, players: readonly Tile[], checkProx: boolean): void {
    const s = p.sprite;
    if (p.state === 'gone') return;
    if (p.state === 'away') {
      if (time < p.until) return;
      const t = this.landTarget(p, players);
      if (!t) { this.hidePigeon(p); return; }
      const to = feet(t);
      const fromLeft = to.x < W / 2 ? p.rng() < 0.7 : p.rng() < 0.3;
      const sx = fromLeft ? -26 : W + 26;
      const sy = Math.max(-20, to.y - 70);
      const ms = Math.hypot(to.x - sx, to.y - sy) / 120 * 1000;
      p.land = { sx, sy, tx: to.x, ty: to.y, t0: time, ms };
      p.state = 'landing';
      s.setVisible(true).setPosition(sx, sy).setFlipX(to.x > sx).setDepth(FLY_DEPTH).anims.play('pg_fly', true);
      return;
    }
    if (p.state === 'landing' && p.land) {
      const k = Math.min(1, (time - p.land.t0) / p.land.ms);
      p.x = p.land.sx + (p.land.tx - p.land.sx) * k;
      p.y = p.land.sy + (p.land.ty - p.land.sy) * k;
      s.setPosition(p.x, p.y);
      if (k >= 1) {
        p.land = null;
        p.state = 'idle';
        p.facing = p.x > W / 2 ? 'left' : 'right';
        this.pose(p);
        s.setPosition(p.x, p.y).setDepth(p.y);
        p.until = time + restMs(p.rng, 700, 2000, this.host.reduced);
      }
      return;
    }
    if (p.state === 'takeoff') {
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      s.setPosition(p.x, p.y);
      if (p.x < -30 || p.x > W + 30 || p.y < -34) {
        s.setVisible(false).anims.stop();
        if (p.until === Infinity) { p.state = 'gone'; return; }
        p.state = 'away';
        p.until = time + 4000 + p.rng() * 5000; // 잠시 뒤 다른 곳에 내려앉는다
      }
      return;
    }
    // idle · peck · walk
    if (checkProx) {
      const me = frac(p.x, p.y);
      if (shouldFlee(me, players)) {
        const near = players.reduce((a, b) => (Math.hypot(a.x - me.x, a.y - me.y) <= Math.hypot(b.x - me.x, b.y - me.y) ? a : b));
        this.fleeFrom(p, near);
        return;
      }
    }
    if (p.state === 'walk') {
      if (this.stepAlong(p, 34, dt)) { s.setPosition(p.x, p.y).setDepth(p.y); return; }
      p.state = 'idle';
      this.pose(p);
      p.until = time + restMs(p.rng, 900, 2400, this.host.reduced);
      return;
    }
    s.setDepth(p.y);
    if (time < p.until) return;
    this.pigeonDecide(p, time);
  }

  private pigeonDecide(p: Pigeon, time: number): void {
    const wet = !!this.world && isWet(this.world.family, this.cond);
    const here = tileOf(p.x, p.y);
    const r = p.rng();
    if (wet && this.spots.shelter.length && !this.spots.shelter.some((t) => t.x === here.x && t.y === here.y)) {
      const dest = pickOne(p.rng, this.spots.shelter);
      if (dest && this.startPath(p, dest, 18)) { this.beginWalk(p); return; }
    }
    if (r < 0.45) { // 쪼기
      if (p.facing === 'up' || p.facing === 'down') p.facing = p.rng() < 0.5 ? 'left' : 'right';
      p.sprite.setFlipX(p.facing === 'right').anims.play('pg_peck', true); // 쪼기는 애니메이션일 뿐, 상태는 idle 그대로 다음 결정까지
      p.until = time + (this.host.reduced ? 2400 : 1500 + p.rng() * 1700);
      return;
    }
    if (r < 0.8 && !wet) {
      const dest = pickOne(p.rng, nearTiles(this.walkList, here, 4, 1));
      if (dest && this.startPath(p, dest, 7)) { this.beginWalk(p); return; }
    }
    p.facing = p.rng() < 0.5 ? 'left' : 'right';
    this.pose(p);
    p.until = time + restMs(p.rng, 900, 2600, this.host.reduced);
  }

  private beginWalk(p: Pigeon): void {
    p.state = 'walk';
  }

  // ---------------------------------------------------------------- 고양이

  private catPose(c: Cat, pose: CatPose): void {
    c.pose = pose;
    const s = c.sprite;
    const side = c.facing === 'right' ? 'right' : 'left';
    s.setFlipX(false);
    if (pose === 'stand') { s.anims.stop(); s.setFrame(CAT_ROW.stand * ANIMAL.cols + FACING_COL[c.facing]); return; }
    if (pose === 'walk') return;
    s.setFlipX(side === 'right');
    s.anims.play(`ct_${c.coat}_${pose === 'bench' ? 'sleep' : pose}`, true);
  }

  private catGetDown(c: Cat, time: number): void {
    const base = c.bench;
    c.bench = null;
    if (!base) return;
    const seat = { x: base.x, y: base.y + 1 };
    const dest = pickOne(c.rng, nearTiles(this.walkList, seat, 3, 1).filter((t) => !this.occupied(t))) ?? seat;
    const p = feet(seat);
    c.sprite.setPosition(p.x, p.y);
    c.x = p.x; c.y = p.y;
    c.path = findPath(this.pathGrid!, seat, dest).slice(0, 8);
    this.catWalk(c, time);
  }

  private occupied(t: Tile): boolean {
    return this.host.players().some((p) => p.x === t.x && p.y === t.y);
  }

  private catWalk(c: Cat, time: number): void {
    c.pose = 'walk';
    c.until = time;
  }

  private updateCat(c: Cat, time: number, dt: number, players: readonly Tile[]): void {
    const s = c.sprite;
    if (c.pose === 'bench') {
      s.setDepth((c.bench!.y + 1) * T + 1);
      if (c.bench && benchNeeded(c.bench, players)) { this.catGetDown(c, time); return; } // 그 벤치에 앉으려 하면 내려간다
      if (time < c.until) return;
      this.catGetDown(c, time);
      c.until = time + restMs(c.rng, 1200, 3000, this.host.reduced);
      return;
    }
    s.setDepth(c.y);
    if (c.pose === 'walk') {
      if (c.path.length) {
        const dir = this.dirOfNext(c);
        if (dir && dir !== c.facing) { c.facing = dir; }
        this.catWalkAnim(c);
        if (this.stepAlong(c, 30, dt)) { s.setPosition(c.x, c.y); return; }
      }
      s.setPosition(c.x, c.y);
      const then = c.then;
      c.then = null;
      if (then === 'bench' && this.tryClimb(c, time)) return;
      this.catPose(c, then === 'sleep' ? 'sleep' : 'sit');
      c.until = time + (then === 'sleep' ? 12_000 + c.rng() * 10_000 : restMs(c.rng, 2500, 6000, this.host.reduced));
      return;
    }
    if (time < c.until) return;
    this.catDecide(c, time, players);
  }

  private dirOfNext(c: Cat): Facing | null {
    const n = c.path[0];
    if (!n) return null;
    const dx = n.x * T + FEET_X - c.x, dy = n.y * T + T - c.y;
    if (Math.abs(dx) >= Math.abs(dy)) return dx < 0 ? 'left' : 'right';
    return dy < 0 ? 'up' : 'down';
  }

  private catWalkAnim(c: Cat): void {
    const key = `ct_${c.coat}_walk_${c.facing}`;
    if (c.sprite.anims.currentAnim?.key !== key || !c.sprite.anims.isPlaying) c.sprite.setFlipX(false).anims.play(key, true);
  }

  private tryClimb(c: Cat, time: number): boolean {
    const here = tileOf(c.x, c.y);
    const bench = this.spots.benches.find((b) => b.x === here.x && b.y + 1 === here.y);
    if (!bench || this.occupied(here) || !this.world || isWet(this.world.family, this.cond) || isNightOutside(this.world.family, this.cond)) return false;
    c.bench = bench;
    c.x = bench.x * T + FEET_X;
    c.y = bench.y * T + 12; // 벤치 윗면에 올라앉는다
    c.sprite.setPosition(c.x, c.y);
    c.facing = c.rng() < 0.5 ? 'left' : 'right';
    this.catPose(c, 'bench');
    c.until = time + 25_000 + c.rng() * 30_000;
    return true;
  }

  private catDecide(c: Cat, time: number, players: readonly Tile[]): void {
    const family = this.world!.family;
    const wet = isWet(family, this.cond), night = isNightOutside(family, this.cond);
    const here = tileOf(c.x, c.y);
    const near = players.length
      ? players.reduce((a, b) => (Math.hypot(a.x - here.x, a.y - here.y) <= Math.hypot(b.x - here.x, b.y - here.y) ? a : b))
      : null;
    const dist = near ? Math.hypot(near.x - here.x, near.y - here.y) : Infinity;
    // 비·눈: 처마·정류장·벤치 밑으로 가서 웅크린다
    if (wet) {
      const covers = [...this.spots.shelter, ...this.spots.benches.map((b) => ({ x: b.x, y: b.y + 1 })).filter((t) => this.walk.has(t.y * this.world!.grid.cols + t.x))];
      const inCover = covers.some((t) => t.x === here.x && t.y === here.y);
      if (!inCover && covers.length) {
        const dest = pickOne(c.rng, nearTiles(covers, here, 99).sort((a, b) => Math.abs(a.x - here.x) + Math.abs(a.y - here.y) - Math.abs(b.x - here.x) - Math.abs(b.y - here.y)).slice(0, 4));
        if (dest && this.startPath(c, dest, 40)) { c.then = 'sleep'; this.catWalk(c, time); return; }
      }
      this.catPose(c, 'sleep');
      c.until = time + 8000 + c.rng() * 6000;
      return;
    }
    // 밤: 가로등 근처로 간다
    if (night && this.spots.light.length && !this.spots.light.some((t) => t.x === here.x && t.y === here.y)) {
      const dest = pickOne(c.rng, nearTiles(this.spots.light, here, 99).sort((a, b) => Math.abs(a.x - here.x) + Math.abs(a.y - here.y) - Math.abs(b.x - here.x) - Math.abs(b.y - here.y)).slice(0, 5));
      if (dest && this.startPath(c, dest, 40)) { c.then = 'sit'; this.catWalk(c, time); return; }
    }
    // 사람이 가까이 오면 도망가지 않고 가끔 쳐다보거나 따라온다
    if (near && dist <= 7 && c.rng() < 0.32) {
      if (dist > 2.5 && c.rng() < 0.5) {
        const pool = nearTiles(this.walkList, near, 2, 1).filter((t) => !this.occupied(t));
        const dest = pickOne(c.rng, pool);
        if (dest && this.startPath(c, dest, 14)) { c.then = 'sit'; this.catWalk(c, time); return; }
      }
      c.facing = Math.abs(near.x - here.x) >= Math.abs(near.y - here.y) ? (near.x < here.x ? 'left' : 'right') : (near.y < here.y ? 'up' : 'down');
      this.catPose(c, 'stand');
      c.until = time + restMs(c.rng, 1800, 3200, false);
      return;
    }
    const benchFree = !night && this.spots.benches.some((b) => !this.occupied({ x: b.x, y: b.y + 1 }));
    const wish = catWish(c.rng, { wet, night, benchFree });
    if (wish === 'walk') {
      const pool = night && this.spots.light.length ? nearTiles(this.spots.light, here, 6, 1) : nearTiles(this.walkList, here, 6, 2);
      const dest = pickOne(c.rng, pool);
      if (dest && this.startPath(c, dest, 14)) { c.then = 'sit'; this.catWalk(c, time); return; }
    } else if (wish === 'bench') {
      const free = this.spots.benches.filter((b) => !this.occupied({ x: b.x, y: b.y + 1 }) && this.walk.has((b.y + 1) * this.world!.grid.cols + b.x));
      const b = pickOne(c.rng, free.sort((a, d) => Math.abs(a.x - here.x) + Math.abs(a.y - here.y) - Math.abs(d.x - here.x) - Math.abs(d.y - here.y)).slice(0, 2));
      if (b && this.startPath(c, { x: b.x, y: b.y + 1 }, 30)) { c.then = 'bench'; this.catWalk(c, time); return; }
    }
    if (wish === 'sleep') { this.faceSide(c); this.catPose(c, 'sleep'); c.until = time + restMs(c.rng, 12_000, 24_000, false); return; }
    if (wish === 'groom') { this.faceSide(c); this.catPose(c, 'groom'); c.until = time + restMs(c.rng, 3000, 5500, false); return; }
    this.faceSide(c);
    this.catPose(c, 'sit');
    c.until = time + restMs(c.rng, 4000, 9000, this.host.reduced);
  }

  private faceSide(c: Cat): void {
    if (c.facing === 'up' || c.facing === 'down') c.facing = c.rng() < 0.5 ? 'left' : 'right';
  }

  // ---------------------------------------------------------------- 공통 이동

  /** 현재 칸에서 dest 까지 경로를 구한다(BFS는 여기서만). 너무 멀면 포기 */
  private startPath(a: Pigeon | Cat, dest: Tile, maxLen: number): boolean {
    if (!this.pathGrid) return false;
    const path = findPath(this.pathGrid, tileOf(a.x, a.y), dest);
    if (!path.length || path.length > maxLen) return false;
    a.path = path;
    return true;
  }

  /** 경로를 따라 speed(px/s)로 한 걸음. 남은 경로가 있으면 true */
  private stepAlong(a: Pigeon | Cat, speed: number, dt: number): boolean {
    const n = a.path[0];
    if (!n) return false;
    const tx = n.x * T + FEET_X, ty = n.y * T + T;
    const dx = tx - a.x, dy = ty - a.y;
    const d = Math.hypot(dx, dy);
    const step = speed * dt * (this.host.reduced ? 0.8 : 1);
    if (Math.abs(dx) >= Math.abs(dy)) a.facing = dx < 0 ? 'left' : 'right'; else a.facing = dy < 0 ? 'up' : 'down';
    if (d <= step) { a.x = tx; a.y = ty; a.path.shift(); } else { a.x += (dx / d) * step; a.y += (dy / d) * step; }
    if ('vx' in a) { // 비둘기
      const key = `pg_walk_${a.facing}`;
      if (a.sprite.anims.currentAnim?.key !== key || !a.sprite.anims.isPlaying) a.sprite.setFlipX(false).anims.play(key, true);
    }
    return a.path.length > 0 || d > step;
  }

  // ---------------------------------------------------------------- 고양이 쓰다듬기

  /** 월드 좌표가 (보이는) 고양이 위인가: 탭 판정 여유 포함. 클릭 이동과 겹치지 않게 PlazaScene 이 먼저 묻는다 */
  hitCat(wx: number, wy: number): boolean {
    const c = this.cat;
    if (!c || !c.sprite.visible) return false;
    return wx >= c.x - 12 && wx <= c.x + 12 && wy >= c.y - 19 && wy <= c.y + 4;
  }

  /** 하트 말풍선을 잠깐 띄운다 */
  petCat(): void {
    const c = this.cat;
    if (!c) return;
    this.killHeart(c);
    const h = this.scene.add.image(c.x, c.y - 22, 'animal_heart').setOrigin(0.5, 1).setDepth(HEART_DEPTH);
    c.heart = h;
    this.scene.tweens.add({
      targets: h, y: h.y - 6, alpha: { from: 1, to: 0.15 }, delay: 0, duration: 1500, ease: 'Sine.easeOut',
      onComplete: () => { if (c.heart === h) c.heart = null; h.destroy(); },
    });
    if (c.pose !== 'bench' && c.pose !== 'walk') { // 쓰다듬으면 잠깐 이쪽을 본다
      c.facing = 'down';
      this.catPose(c, 'stand');
      c.until = this.host.now() + 1800;
    }
  }

  private killHeart(c: Cat): void {
    if (!c.heart) return;
    this.scene.tweens.killTweensOf(c.heart);
    c.heart.destroy();
    c.heart = null;
  }

  // ---------------------------------------------------------------- 정리

  private clear(): void {
    for (const p of this.pigeons) p.sprite.destroy();
    this.pigeons = [];
    if (this.cat) {
      this.killHeart(this.cat);
      this.cat.sprite.destroy();
      this.cat = null;
    }
    this.world = null;
  }

  destroy(): void {
    this.clear();
  }

  /** 개발 전용: 마리 수·고양이(털색 0~2, null 없음)를 강제하고 다시 만든다 */
  debugForce(f: { pigeons?: number; cat?: number | null } | null): void {
    this.forced = f;
    this.rebuild(this.lastWorld);
  }

  /** 개발·테스트 확인용 상태 */
  debug(): { pigeons: { state: string; tile: Tile; visible: boolean }[]; cat: { pose: string; tile: Tile; coat: string; bench: boolean } | null; cond: Conditions } {
    return {
      pigeons: this.pigeons.map((p) => ({ state: p.state, tile: tileOf(p.x, p.y), visible: p.sprite.visible })),
      cat: this.cat ? { pose: this.cat.pose, tile: tileOf(this.cat.x, this.cat.y), coat: this.cat.coat, bench: this.cat.bench !== null } : null,
      cond: this.cond,
    };
  }

  // ---------------------------------------------------------------- 텍스처·애니메이션(장면에 한 번)

  private static makeTextures(scene: Phaser.Scene): void {
    if (scene.textures.exists('animal_heart')) return;
    // 하트 말풍선 11x12: 진한 테두리 · 흰 바탕 · 빨간 하트
    const O = 0x3a2a2c, Wh = 0xffffff, R = 0xe8506e, P = 0xffa9bb;
    const g = scene.make.graphics({ x: 0, y: 0 }, false);
    const px = (x: number, y: number, c: number): void => { g.fillStyle(c, 1); g.fillRect(x, y, 1, 1); };
    for (let y = 0; y < 10; y++) {
      for (let x = 0; x < 11; x++) {
        const corner = (x === 0 || x === 10) && (y === 0 || y === 9);
        if (corner) continue;
        const edge = x === 0 || x === 10 || y === 0 || y === 9;
        px(x, y, edge ? O : Wh);
      }
    }
    const heart = ['.RR.RR.', 'RPRRRRR', 'RRRRRRR', '.RRRRR.', '..RRR..', '...R...'];
    heart.forEach((row, j) => [...row].forEach((ch, i) => { if (ch !== '.') px(2 + i, 2 + j, ch === 'P' ? P : R); }));
    px(4, 10, O); px(5, 10, Wh); px(6, 10, O); px(5, 11, O); // 말풍선 꼬리
    g.generateTexture('animal_heart', 11, 12);
    g.destroy();
  }

  private static makeAnims(scene: Phaser.Scene): void {
    const a = scene.anims;
    const mk = (id: string, sheet: string, r: number, cols: number[], fps: number, repeat = -1): void => {
      if (a.exists(id)) return;
      a.create({ key: id, frames: cols.map((c) => ({ key: sheet, frame: r * ANIMAL.cols + c })), frameRate: fps, repeat });
    };
    const pg = ANIMAL.pigeon.key;
    for (const d of ['down', 'left', 'right', 'up'] as const) mk(`pg_walk_${d}`, pg, PIGEON_ROW.walk[d], [0, 1, 2, 3], 9);
    mk('pg_peck', pg, PIGEON_ROW.peck, [3, 0, 1, 2, 1, 0, 3, 3], 7);
    mk('pg_fly', pg, PIGEON_ROW.fly, [0, 1, 2, 3], 13);
    for (const coat of ANIMAL.cat.coats) {
      const k = catSheetKey(coat);
      for (const d of ['down', 'left', 'right', 'up'] as const) mk(`ct_${coat}_walk_${d}`, k, CAT_ROW.walk[d], [0, 1, 2, 3], 8);
      mk(`ct_${coat}_sit`, k, CAT_ROW.sit, [1, 2, 3, 2], 3);
      mk(`ct_${coat}_sleep`, k, CAT_ROW.sleep, [1, 2, 3, 2], 1.6);
      mk(`ct_${coat}_groom`, k, CAT_ROW.groom, [0, 1, 2, 3], 4);
    }
  }
}
export type { CatCoat };

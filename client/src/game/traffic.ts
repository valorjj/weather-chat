import Phaser from 'phaser';
import { MAP_COLS, TILE_SIZE, decorKey } from '../assets/manifest';
import type { LaneSpec, Rect } from './mapFeatures';
import { currentSignal, signalAdvance, type SignalState } from './signal';
import { prefersReducedMotion } from './weatherFx';

/**
 * 차도를 지나가는 서울 시내버스 (ADR-057, 순수 장식). 파랑(간선)·초록(지선 전기버스) 그림을 번갈아 쓴다.
 * 위 차선은 왼쪽으로(그림을 뒤집음), 아래 차선은 오른쪽으로 달린다. 충돌·서버 상태와 무관하고,
 * depth는 그림 아래 가장자리 y라 횡단보도를 건너는 캐릭터와 앞뒤가 자연스럽게 정렬된다.
 * 위 차선 버스는 정류장 앞(차선의 stopX)에서 잠깐 서고, 횡단보도에 사람이 있으면 그 앞에서 기다리며,
 * 앞차와 너무 가까우면 멈춘다 (ADR-058). 신호가 빨강이면(노랑일 땐 정지선을 아직 안 넘은 차만) 정지선 앞에서 서서
 * 줄을 서고, 초록이 되면 출발한다 (ADR-102, signal.ts).
 */

export const BUS_W = 96;
/** 기준 높이(차선 y는 높이 32 버스의 윗변). 2층 버스는 더 크지만 아래 가장자리(바퀴 닿는 선)를 같은 선에 둔다 */
export const BUS_H = 32;

/**
 * 달리는 버스 종류(ADR-057·098). 차례대로 번갈아 나오므로 목록에 넣은 횟수가 곧 빈도다
 * (파랑·초록·빨간 2층이 한 번씩 = 비슷한 빈도. 더 자주 보이게 하려면 그 이름을 한 번 더 넣는다).
 */
export const BUS_ROTATION: readonly { name: 'bus_blue' | 'bus_green' | 'bus_red2'; h: number }[] = [
  { name: 'bus_blue', h: 32 },
  { name: 'bus_green', h: 32 },
  { name: 'bus_red2', h: 48 },
];

/** n번째로 나올 버스 */
export function busKindAt(n: number): (typeof BUS_ROTATION)[number] {
  return BUS_ROTATION[((n % BUS_ROTATION.length) + BUS_ROTATION.length) % BUS_ROTATION.length];
}

/** 그림 윗변 y: 키가 큰 버스는 위로 자라고 아래 가장자리는 laneY + BUS_H 로 같다 */
export function busTopY(laneY: number, h: number): number {
  return laneY + BUS_H - h;
}
const WORLD_W = MAP_COLS * TILE_SIZE;

/** 위쪽 차도(modern_cbd)를 지나가는 택시 옆모습 그림 폭(taxi.ts TAXI_SIDE_W 와 같다) */
export const TAXI_W = 48;

/** 차선의 n번째 차량이 택시인가: taxiEvery 번째마다(없으면 버스만). 택시는 버스 순서(busKindAt)를 건너뛰지 않는다 */
export function isTaxiAt(lane: Lane, n: number): boolean {
  return lane.taxiEvery !== undefined && (n + 1) % lane.taxiEvery === 0;
}

export const DWELL_MS = 4500;
const HOLD_MARGIN = 4;
const FOLLOW_GAP = 10;

/** 차선 사양은 맵의 bus_lane 오브젝트에서 온다(mapFeatures.ts, ADR-088) */
export type Lane = LaneSpec;

/** 횡단보도 사각형 → 가로 범위 [왼쪽 x, 오른쪽 x) */
export function crosswalkSpan(r: Rect | null): [number, number] | null {
  return r ? [r.x, r.x + r.w] : null;
}

/** 버스가 화면 밖에서 시작하는 x(왼쪽 윗변 기준) */
export function startX(dir: 1 | -1, w = BUS_W): number {
  return dir === 1 ? -w : WORLD_W;
}

/** 화면을 완전히 벗어났는가 */
export function isGone(x: number, dir: 1 | -1, w = BUS_W): boolean {
  return dir === 1 ? x >= WORLD_W : x <= -w;
}

/** 다음 버스까지 기다릴 시간(ms): gapMs 구간에서 r(0~1)로 고른다 */
export function nextGap(lane: Lane, r: number): number {
  return lane.gapMs[0] + (lane.gapMs[1] - lane.gapMs[0]) * r;
}

/** 횡단보도에 사람이 있어 아직 들어가지 않은 버스는 그 앞에서 기다린다. step = 이번 프레임에 가는 px(부호 포함) */
export function crosswalkHold(x: number, dir: 1 | -1, step: number, busy: boolean, span: [number, number] | null): boolean {
  if (!busy || !span) return false;
  if (dir === -1) return x > span[1] && x + step <= span[1] + HOLD_MARGIN;
  const front = x + BUS_W;
  return front < span[0] && front + step >= span[0] - HOLD_MARGIN;
}

/** 앞차(같은 진행 방향으로 앞선 차)와 너무 가까우면 기다린다. leadX는 앞차 왼쪽 x(없으면 null), w·leadW는 차 폭 */
export function followHold(x: number, dir: 1 | -1, leadX: number | null, w = BUS_W, leadW = BUS_W): boolean {
  if (leadX === null) return false;
  const gap = dir === 1 ? leadX - (x + w) : x - (leadX + leadW);
  return gap < FOLLOW_GAP;
}

export interface Span { x: number; w: number }

interface Running { img: Phaser.GameObjects.Image; lane: Lane; dwelled: boolean; dwell: number; w: number }

export class Traffic {
  private running: Running[] = [];
  private wait: number[];
  private n = 0;
  private laneCount = 0; // 택시를 섞는 차선(taxiEvery)용: 지금까지 나온 차량 수
  private reduced = prefersReducedMotion();
  /** 위 차선(서쪽 진행)에 서 있는 다른 차(택시 등): 버스는 이를 앞차처럼 피한다 */
  obstacles: Span[] = [];
  /** 시계(테스트·데모에서 바꿀 수 있다). 신호는 이 시계의 벽시계 시각으로 정해진다(ADR-102) */
  clock: () => number = Date.now;

  /** 지금 신호 (택시도 같은 값을 쓴다) */
  signal(): SignalState {
    return currentSignal(this.clock);
  }

  /** 장소의 맵이 바뀌어 차도가 없어지거나 달라질 때: 달리는 버스를 모두 지운다 */
  destroy(): void {
    for (const r of this.running) r.img.destroy();
    this.running = [];
  }

  /** 지금 달리는 버스 그림들(밤 불빛이 따라다닌다, ADR-101) */
  images(): Phaser.GameObjects.Image[] {
    return this.running.map((r) => r.img);
  }

  /** 위 차선(서쪽 진행)을 달리는 버스의 가로 범위 */
  westSpans(): Span[] {
    return this.running.filter((r) => r.lane.dir === -1).map((r) => ({ x: r.img.x, w: r.w }));
  }

  constructor(private scene: Phaser.Scene, private lanes: readonly Lane[] = [], private crosswalk: [number, number] | null = null) {
    this.wait = lanes.map((l, i) => (i === 0 ? 2500 : 6000) + nextGap(l, Math.random()) * 0.2);
  }

  update(delta: number, crosswalkBusy = false): void {
    if (this.reduced) return; // 움직임 줄이기: 버스를 달리게 하지 않는다
    this.lanes.forEach((lane, i) => {
      this.wait[i] -= delta;
      if (this.wait[i] <= 0) {
        this.spawn(lane);
        this.wait[i] = nextGap(lane, Math.random());
      }
    });
    for (const r of [...this.running]) {
      const { lane, img } = r;
      if (r.dwell > 0) { r.dwell -= delta; continue; } // 정류장에서 승하차 중
      const step = lane.dir * lane.speed * (delta / 1000);
      const lead = this.running
        .filter((q) => q !== r && q.lane === lane && (lane.dir === 1 ? q.img.x > img.x : q.img.x < img.x))
        .sort((a, b) => Math.abs(a.img.x - img.x) - Math.abs(b.img.x - img.x))[0];
      let leadX: number | null = lead ? lead.img.x : null;
      let leadW = lead ? lead.w : BUS_W;
      if (lane.dir === -1) {
        for (const o of this.obstacles) {
          if (o.x < img.x && (leadX === null || o.x + o.w > leadX + BUS_W)) { leadX = o.x; leadW = o.w; }
        }
      }
      if (!(crosswalkHold(img.x, lane.dir, step, crosswalkBusy, this.crosswalk) || followHold(img.x, lane.dir, leadX, r.w, leadW))) {
        img.x = signalAdvance(img.x, lane.dir, step, r.w, this.signal(), this.crosswalk); // 빨강·노랑이면 정지선 앞에서 멈춘다 (ADR-102)
        if (lane.stopX !== undefined && !r.dwelled && lane.dir === -1 && img.x <= lane.stopX) {
          img.x = lane.stopX;
          r.dwelled = true;
          r.dwell = DWELL_MS;
        }
      }
      if (isGone(img.x, lane.dir, r.w)) {
        img.destroy();
        this.running = this.running.filter((q) => q !== r);
      }
    }
  }

  private spawn(lane: Lane): void {
    const taxi = isTaxiAt(lane, this.laneCount++);
    const kind = taxi ? null : busKindAt(this.n++);
    const w = taxi ? TAXI_W : BUS_W;
    const img = this.scene.add.image(startX(lane.dir, w), kind ? busTopY(lane.y, kind.h) : lane.y, decorKey(kind ? kind.name : 'taxi_side')).setOrigin(0, 0);
    img.setFlipX(lane.dir === -1).setDepth(lane.y + BUS_H);
    this.running.push({ img, lane, dwelled: false, dwell: 0, w });
  }
}

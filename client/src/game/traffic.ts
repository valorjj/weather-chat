import Phaser from 'phaser';
import { MAP_COLS, TILE_SIZE, decorKey } from '../assets/manifest';
import { prefersReducedMotion } from './weatherFx';

/**
 * 차도를 지나가는 서울 시내버스 (ADR-057, 순수 장식). 파랑(간선)·초록(지선 전기버스) 그림을 번갈아 쓴다.
 * 위 차선은 왼쪽으로(그림을 뒤집음), 아래 차선은 오른쪽으로 달린다. 충돌·서버 상태와 무관하고,
 * depth는 그림 아래 가장자리 y라 횡단보도를 건너는 캐릭터와 앞뒤가 자연스럽게 정렬된다.
 * 위 차선 버스는 정류장 앞(STOP_X)에서 잠깐 서고, 횡단보도(13~16열)에 사람이 있으면 그 앞에서 기다리며,
 * 앞차와 너무 가까우면 멈춘다 (ADR-058).
 */

export const BUS_W = 96;
export const BUS_H = 32;
const WORLD_W = MAP_COLS * TILE_SIZE;

/** 횡단보도 x 범위(px, 13~16열)와 정류장 앞 정차 위치(버스 왼쪽 x, 정류장 20~23열 가운데에 버스 가운데가 오도록) */
export const CROSSWALK_X: [number, number] = [13 * TILE_SIZE, 17 * TILE_SIZE];
export const STOP_X = 21.5 * TILE_SIZE - BUS_W / 2;
export const DWELL_MS = 4500;
const HOLD_MARGIN = 4;
const FOLLOW_GAP = 10;

export interface Lane { y: number; dir: 1 | -1; speed: number; gapMs: [number, number]; stopX?: number }
/** 차도 12~16행: 위 차선(13행, 서쪽 진행)·아래 차선(15행, 동쪽 진행). y는 그림 윗변 */
export const LANES: Lane[] = [
  { y: 13 * TILE_SIZE - 14, dir: -1, speed: 34, gapMs: [9000, 17000], stopX: STOP_X },
  { y: 15 * TILE_SIZE - 12, dir: 1, speed: 30, gapMs: [12000, 20000] },
];

/** 버스가 화면 밖에서 시작하는 x(왼쪽 윗변 기준) */
export function startX(dir: 1 | -1): number {
  return dir === 1 ? -BUS_W : WORLD_W;
}

/** 화면을 완전히 벗어났는가 */
export function isGone(x: number, dir: 1 | -1): boolean {
  return dir === 1 ? x >= WORLD_W : x <= -BUS_W;
}

/** 다음 버스까지 기다릴 시간(ms): gapMs 구간에서 r(0~1)로 고른다 */
export function nextGap(lane: Lane, r: number): number {
  return lane.gapMs[0] + (lane.gapMs[1] - lane.gapMs[0]) * r;
}

/** 횡단보도에 사람이 있어 아직 들어가지 않은 버스는 그 앞에서 기다린다. step = 이번 프레임에 가는 px(부호 포함) */
export function crosswalkHold(x: number, dir: 1 | -1, step: number, busy: boolean): boolean {
  if (!busy) return false;
  if (dir === -1) return x > CROSSWALK_X[1] && x + step <= CROSSWALK_X[1] + HOLD_MARGIN;
  const front = x + BUS_W;
  return front < CROSSWALK_X[0] && front + step >= CROSSWALK_X[0] - HOLD_MARGIN;
}

/** 앞차(같은 진행 방향으로 앞선 차)와 너무 가까우면 기다린다. leadX는 앞차 왼쪽 x(없으면 null), w·leadW는 차 폭 */
export function followHold(x: number, dir: 1 | -1, leadX: number | null, w = BUS_W, leadW = BUS_W): boolean {
  if (leadX === null) return false;
  const gap = dir === 1 ? leadX - (x + w) : x - (leadX + leadW);
  return gap < FOLLOW_GAP;
}

export interface Span { x: number; w: number }

interface Running { img: Phaser.GameObjects.Image; lane: Lane; dwelled: boolean; dwell: number }

export class Traffic {
  private running: Running[] = [];
  private wait: number[];
  private n = 0;
  private reduced = prefersReducedMotion();
  /** 위 차선(서쪽 진행)에 서 있는 다른 차(택시 등): 버스는 이를 앞차처럼 피한다 */
  obstacles: Span[] = [];

  /** 위 차선(서쪽 진행)을 달리는 버스의 가로 범위 */
  westSpans(): Span[] {
    return this.running.filter((r) => r.lane.dir === -1).map((r) => ({ x: r.img.x, w: BUS_W }));
  }

  constructor(private scene: Phaser.Scene) {
    this.wait = LANES.map((l, i) => (i === 0 ? 2500 : 6000) + nextGap(l, Math.random()) * 0.2);
  }

  update(delta: number, crosswalkBusy = false): void {
    if (this.reduced) return; // 움직임 줄이기: 버스를 달리게 하지 않는다
    LANES.forEach((lane, i) => {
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
      let leadW = BUS_W;
      if (lane.dir === -1) {
        for (const o of this.obstacles) {
          if (o.x < img.x && (leadX === null || o.x + o.w > leadX + BUS_W)) { leadX = o.x; leadW = o.w; }
        }
      }
      if (!(crosswalkHold(img.x, lane.dir, step, crosswalkBusy) || followHold(img.x, lane.dir, leadX, BUS_W, leadW))) {
        img.x += step;
        if (lane.stopX !== undefined && !r.dwelled && lane.dir === -1 && img.x <= lane.stopX) {
          img.x = lane.stopX;
          r.dwelled = true;
          r.dwell = DWELL_MS;
        }
      }
      if (isGone(img.x, lane.dir)) {
        img.destroy();
        this.running = this.running.filter((q) => q !== r);
      }
    }
  }

  private spawn(lane: Lane): void {
    const key = decorKey(this.n++ % 2 === 0 ? 'bus_blue' : 'bus_green');
    const img = this.scene.add.image(startX(lane.dir), lane.y, key).setOrigin(0, 0);
    img.setFlipX(lane.dir === -1).setDepth(lane.y + BUS_H);
    this.running.push({ img, lane, dwelled: false, dwell: 0 });
  }
}

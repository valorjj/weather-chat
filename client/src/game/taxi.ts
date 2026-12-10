import Phaser from 'phaser';
import { MAP_COLS, TILE_SIZE, decorKey } from '../assets/manifest';
import type { TaxiBaySpec } from './mapFeatures';
import { crosswalkHold, followHold, type Lane, type Span, type Traffic } from './traffic';
import { signalAdvance } from './signal';
import { prefersReducedMotion } from './weatherFx';

/**
 * 택시 승강장 (ADR-059·060, 순수 장식). 택시는 보도를 뚫은 '택시 베이'(차도 칸, x2~5·y9~11) 안에 주차해 있고,
 * 베이 안 자리는 y=10행(밑동이 11행)이라 앞으로 한 칸(32px)만 나오면 12행 차선이다. 승강장의 택시는 가끔 앞쪽(남쪽)으로 나와 차도 위 차선으로 들어서 서쪽으로 떠나고,
 * 한동안 뒤 다시 서쪽 진행으로 돌아와 제 자리에 후진해 들어간다. 횡단보도에 사람이 있으면 기다리고
 * 버스와는 간격을 둔다. 자리 칸의 충돌은 맵이 그대로 막아 두므로 택시가 없어도 자리는 비어 있을 뿐이다.
 */
export const TAXI_FRONT = 32; // 정면 그림 32x32
export const TAXI_SIDE_W = 48; // 옆모습 48x32
const WORLD_W = MAP_COLS * TILE_SIZE;
const SPEED = 34;
const OUT_SPEED = 40;

export type TaxiPhase = 'parked' | 'out' | 'leave' | 'away' | 'back' | 'in';

/** 택시가 차도로 나서도 되는지: 승강장 앞 차선(자리 x 주변)에 버스·택시가 없어야 한다 */
export function laneClear(slotX: number, spans: readonly Span[], margin = 70): boolean {
  return spans.every((s) => s.x + s.w < slotX - margin || s.x > slotX + TAXI_FRONT + margin);
}

interface Taxi {
  img: Phaser.GameObjects.Image;
  slot: { x: number; y: number };
  phase: TaxiPhase;
  wait: number;
}

export class TaxiStand {
  private taxis: Taxi[];
  private reduced = prefersReducedMotion();

  /**
   * slots = 맵의 taxi 오브젝트(주차 자리), bay = 맵의 taxi_bay(정면 택시가 차선에 들어서는 y), lane = 택시가 떠나고 돌아오는
   * 서쪽 진행 차선(맵의 bus_lane). 베이나 서쪽 차선이 없으면 TaxiStand를 만들지 않는다(PlazaScene).
   */
  private laneFrontY: number;
  private sideY: number;

  constructor(scene: Phaser.Scene, private traffic: Traffic, slots: { x: number; y: number }[], bay: TaxiBaySpec, lane: Lane, private crosswalk: [number, number] | null = null) {
    this.laneFrontY = bay.laneFrontY;
    this.sideY = lane.y; // 위 차선 버스와 같은 높이
    this.taxis = slots.map((slot, i) => {
      const img = scene.add.image(slot.x, slot.y, decorKey('taxi')).setOrigin(0, 0).setDepth(slot.y + TAXI_FRONT);
      return { img, slot, phase: 'parked' as TaxiPhase, wait: 8000 + i * 9000 + Math.random() * 8000 };
    });
  }

  update(delta: number, crosswalkBusy: boolean): void {
    if (this.reduced) return;
    const dt = delta / 1000;
    const obstacles: Span[] = [];
    for (const t of this.taxis) {
      const { img, slot } = t;
      switch (t.phase) {
        case 'parked':
          t.wait -= delta;
          if (t.wait <= 0 && laneClear(slot.x, [...this.traffic.westSpans(), ...this.taxiSpans(t)])) t.phase = 'out';
          break;
        case 'out': // 앞(남쪽)으로 나온다
          img.y = Math.min(this.laneFrontY, img.y + OUT_SPEED * dt);
          img.setDepth(img.y + TAXI_FRONT);
          if (img.y >= this.laneFrontY) {
            img.setTexture(decorKey('taxi_side')).setFlipX(true).setPosition(slot.x - 8, this.sideY).setDepth(this.sideY + 32);
            t.phase = 'leave';
          }
          break;
        case 'leave': // 서쪽으로 떠난다
          img.x -= SPEED * dt;
          if (img.x < -TAXI_SIDE_W) { img.setVisible(false); t.phase = 'away'; t.wait = 12000 + Math.random() * 14000; }
          break;
        case 'away':
          t.wait -= delta;
          if (t.wait <= 0 && laneClear(WORLD_W, [...this.traffic.westSpans(), ...this.taxiSpans(t)], 40)) {
            img.setVisible(true).setTexture(decorKey('taxi_side')).setFlipX(true).setPosition(WORLD_W, this.sideY).setDepth(this.sideY + 32);
            t.phase = 'back';
          }
          break;
        case 'back': { // 서쪽 진행으로 돌아온다(횡단보도·앞차 양보)
          const step = -SPEED * dt;
          const lead = [...this.traffic.westSpans(), ...this.taxiSpans(t)].filter((s) => s.x < img.x).sort((a, b) => b.x - a.x)[0];
          if (!crosswalkHold(img.x, -1, step, crosswalkBusy, this.crosswalk) && !followHold(img.x, -1, lead ? lead.x : null, TAXI_SIDE_W, lead ? lead.w : 0)) img.x = signalAdvance(img.x, -1, step, TAXI_SIDE_W, this.traffic.signal(), this.crosswalk); // 신호 대기 (ADR-102)
          if (img.x <= slot.x - 8) {
            img.setTexture(decorKey('taxi')).setFlipX(false).setPosition(slot.x, this.laneFrontY).setDepth(this.laneFrontY + TAXI_FRONT);
            t.phase = 'in';
          }
          break;
        }
        case 'in': // 후진해 자리로 들어간다
          img.y = Math.max(slot.y, img.y - OUT_SPEED * dt);
          img.setDepth(img.y + TAXI_FRONT);
          if (img.y <= slot.y) { t.phase = 'parked'; t.wait = 15000 + Math.random() * 20000; }
          break;
      }
      // 차선에 걸쳐 있는 택시는 버스가 앞차처럼 피한다
      if (t.phase === 'leave' || t.phase === 'back') obstacles.push({ x: img.x, w: TAXI_SIDE_W });
      else if ((t.phase === 'out' || t.phase === 'in') && img.y + TAXI_FRONT > this.laneFrontY + 8) obstacles.push({ x: img.x, w: TAXI_FRONT });
    }
    this.traffic.obstacles = obstacles;
  }

  /** 장소의 맵이 바뀌어 택시 승강장이 없어질 때: 택시 그림을 모두 지운다 */
  destroy(): void {
    for (const t of this.taxis) t.img.destroy();
    this.taxis = [];
  }

  /** 보이는 택시 그림들(밤 불빛이 따라다닌다, ADR-101) */
  images(): Phaser.GameObjects.Image[] {
    return this.taxis.filter((t) => t.img.visible).map((t) => t.img);
  }

  private taxiSpans(except: Taxi): Span[] {
    return this.taxis.filter((t) => t !== except && t.phase !== 'parked' && t.phase !== 'away')
      .map((t) => ({ x: t.img.x, w: t.phase === 'out' || t.phase === 'in' ? TAXI_FRONT : TAXI_SIDE_W }));
  }
}

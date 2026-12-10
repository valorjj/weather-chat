import Phaser from 'phaser';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from '../assets/manifest';
import { NO_GAP_FX, type GapFxPlan } from './gapView';
import { prefersReducedMotion } from './weatherFx';

/**
 * 체감 차이 연출(ADR-131 3단계): 입김(추움)·땀방울(더움)·바람 줄무늬(예상 못한 비바람).
 * 에셋 없이 코드로 만든 작은 텍스처 풀이라 파티클 수는 풀 크기가 상한이다(휴대폰은 절반).
 * 캐릭터 움츠림(1px 아래)은 PlazaScene이 plan.shrink로 처리한다. 켜고 끄는 판단은 gapView.gapFxPlan.
 */

const W = MAP_COLS * TILE_SIZE;
const H = MAP_ROWS * TILE_SIZE;
const DEPTH = 90_000; // 캐릭터·소품 위, 날씨 톤(100_000) 아래
const ROOF_Y = 4 * TILE_SIZE;

const PUFF_CAP = 20;
const SWEAT_CAP = 12;
const STREAK_CAP = 8;

/** 입김·땀이 나올 캐릭터: 머리 꼭대기 y(월드), 입 높이 오프셋은 여기서 더한다 */
export interface GapActor { id: string; x: number; headY: number; dir: 'down' | 'left' | 'right' | 'up' }

interface Mote { img: Phaser.GameObjects.Image; born: number; life: number; vx: number; vy: number; x: number; y: number }

function tex(scene: Phaser.Scene, key: string, w: number, h: number, paint: (g: Phaser.GameObjects.Graphics) => void): void {
  if (scene.textures.exists(key)) return;
  const g = scene.make.graphics({ x: 0, y: 0 }, false);
  paint(g);
  g.generateTexture(key, w, h);
  g.destroy();
}

export class GapFx {
  private plan: GapFxPlan = NO_GAP_FX;
  private puffs: Mote[] = [];
  private sweats: Mote[] = [];
  private streaks: Mote[] = [];
  private next = new Map<string, number>(); // 캐릭터별 다음 입김·땀 시각
  private streakNext = 0;
  private reduced: boolean;
  private scale: number;

  constructor(scene: Phaser.Scene, lowPower: boolean) {
    this.reduced = prefersReducedMotion();
    this.scale = this.reduced ? 0 : lowPower ? 0.5 : 1;
    tex(scene, 'fx_puff', 3, 2, (g) => { g.fillStyle(0xeaf4ff, 1); g.fillRect(0, 0, 3, 2); });
    tex(scene, 'fx_puff_l', 5, 3, (g) => { g.fillStyle(0xeaf4ff, 1); g.fillRect(1, 0, 3, 3); g.fillRect(0, 1, 5, 1); });
    tex(scene, 'fx_sweat', 2, 3, (g) => { g.fillStyle(0x8fd8ff, 1); g.fillRect(0, 1, 2, 2); g.fillRect(0, 0, 1, 1); g.fillStyle(0xe6f7ff, 1); g.fillRect(1, 2, 1, 1); });
    tex(scene, 'fx_streak', 12, 1, (g) => { g.fillStyle(0xffffff, 1); g.fillRect(0, 0, 12, 1); });
    const mk = (key: string): Mote => ({ img: scene.add.image(0, 0, key).setOrigin(0.5, 0.5).setDepth(DEPTH).setVisible(false), born: 0, life: 0, vx: 0, vy: 0, x: 0, y: 0 });
    for (let i = 0; i < Math.round(PUFF_CAP * this.scale); i++) this.puffs.push(mk('fx_puff'));
    for (let i = 0; i < Math.round(SWEAT_CAP * this.scale); i++) this.sweats.push(mk('fx_sweat'));
    for (let i = 0; i < Math.round(STREAK_CAP * this.scale); i++) this.streaks.push(mk('fx_streak'));
  }

  set(plan: GapFxPlan): void {
    this.plan = plan;
    if (plan.breath === 0) this.hide(this.puffs);
    if (!plan.sweat) this.hide(this.sweats);
    if (!plan.streaks) this.hide(this.streaks);
  }

  /** 지금 보이는 입자 수(성능 확인·테스트용) */
  activeCount(): number {
    return [...this.puffs, ...this.sweats, ...this.streaks].filter((m) => m.img.visible).length;
  }

  private hide(list: Mote[]): void { for (const m of list) m.img.setVisible(false); }

  private free(list: Mote[]): Mote | undefined { return list.find((m) => !m.img.visible); }

  update(now: number, actors: readonly GapActor[]): void {
    const p = this.plan;
    if (p.breath > 0) this.emit(now, actors, this.puffs, p.breath === 2 ? 1100 : 2400, (a, m) => this.spawnPuff(a, m, now, p.breath === 2));
    if (p.sweat) this.emit(now, actors, this.sweats, 2600, (a, m) => this.spawnSweat(a, m, now));
    if (p.streaks) this.spawnStreak(now);
    this.move(this.puffs, now);
    this.move(this.sweats, now);
    this.move(this.streaks, now);
  }

  /** 캐릭터마다 interval(±30%)마다 입자 하나. 풀이 차면 건너뛴다 */
  private emit(now: number, actors: readonly GapActor[], pool: Mote[], interval: number, spawn: (a: GapActor, m: Mote) => void): void {
    if (!pool.length) return;
    for (const a of actors) {
      const key = `${pool === this.puffs ? 'p' : 's'}${a.id}`;
      const at = this.next.get(key);
      if (at === undefined) { this.next.set(key, now + Math.random() * interval); continue; } // 처음엔 제각각 시작
      if (now < at) continue;
      this.next.set(key, now + interval * (0.7 + Math.random() * 0.6));
      const m = this.free(pool);
      if (m) spawn(a, m);
    }
  }

  private start(m: Mote, x: number, y: number, vx: number, vy: number, life: number, now: number, alpha: number): void {
    Object.assign(m, { x, y, vx, vy, born: now, life });
    m.img.setPosition(Math.round(x), Math.round(y)).setAlpha(alpha).setVisible(true);
  }

  private spawnPuff(a: GapActor, m: Mote, now: number, strong: boolean): void {
    const side = a.dir === 'left' ? -4 : a.dir === 'right' ? 4 : 0;
    m.img.setTexture(strong ? 'fx_puff_l' : 'fx_puff');
    this.start(m, a.x + side, a.headY + 7, side * 2.5 + (Math.random() - 0.5) * 4, -5 - Math.random() * 2, strong ? 1100 : 800, now, 0.85);
  }

  private spawnSweat(a: GapActor, m: Mote, now: number): void {
    const side = a.dir === 'left' ? 3 : -3; // 이마 옆(바라보는 반대쪽)
    this.start(m, a.x + side + (a.dir === 'right' ? 6 : 0), a.headY + 5, 0, 9, 700, now, 0.95);
  }

  /** 바람 줄무늬: 화면을 오른쪽에서 왼쪽으로 빠르게 가로지른다(비 기울기와 같은 방향) */
  private spawnStreak(now: number): void {
    if (now < this.streakNext) return;
    this.streakNext = now + 250 + Math.random() * 450;
    const m = this.free(this.streaks);
    if (!m) return;
    const y = ROOF_Y + 8 + Math.random() * (H - ROOF_Y - 24);
    const vx = -(260 + Math.random() * 140);
    this.start(m, W + 8, y, vx, 0, (W + 40) / -vx * 1000, now, 0.45);
  }

  private move(list: Mote[], now: number): void {
    for (const m of list) {
      if (!m.img.visible) continue;
      const t = now - m.born;
      if (t >= m.life) { m.img.setVisible(false); continue; }
      const s = t / 1000;
      m.img.setPosition(Math.round(m.x + m.vx * s), Math.round(m.y + m.vy * s));
      if (list !== this.streaks) m.img.setAlpha((list === this.puffs ? 0.85 : 0.95) * (1 - t / m.life));
    }
  }

  destroy(): void {
    for (const m of [...this.puffs, ...this.sweats, ...this.streaks]) m.img.destroy();
    this.next.clear();
  }
}

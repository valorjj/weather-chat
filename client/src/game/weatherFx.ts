import Phaser from 'phaser';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from '../assets/manifest';
import { NO_WEATHER, type WeatherDecision } from './weather';
import type { Rect } from './mapFeatures';
import { pickPiece } from './officeWindows';

/**
 * 광장 날씨 연출 (ADR-052). 에셋 없이 코드로 만든 1~3px 텍스처 파티클 풀 + 화면 톤.
 * 빌딩·캐릭터 위 최상단 depth, 입력을 받지 않는다(interactive 아님). 레이어(비·눈·바람)마다 level(0~1)이
 * 목표값으로 서서히 움직여 전환이 부드럽다. 풀 크기가 상한이라 파티클 수가 고정된다.
 */

const W = MAP_COLS * TILE_SIZE;
const H = MAP_ROWS * TILE_SIZE;
const DEPTH = 100_000;
const ROOF_Y = 4 * TILE_SIZE; // 거리 외벽 행(0~3, ADR-054) 아래부터 바닥 물튐
const FADE_PER_SEC = 0.8; // level 변화 속도 (≈1.2초에 0→1)

const RAIN_CAP = 180;
const HEAVY_CAP = 340;
const SNOW_CAP = 90;
const LEAF_CAP = 6;
const SPLASH_CAP = 24;

/** prefers-reduced-motion이면 톤만 바꾸고 파티클을 크게 줄인다 */
export function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

interface Drop { img: Phaser.GameObjects.Image; vx: number; vy: number; landY: number; on: boolean; phase: number; piece?: Rect }
interface Splash { img: Phaser.GameObjects.Image; until: number }

function makeTexture(scene: Phaser.Scene, key: string, w: number, h: number, paint: (g: Phaser.GameObjects.Graphics) => void): void {
  if (scene.textures.exists(key)) return;
  const g = scene.make.graphics({ x: 0, y: 0 }, false);
  paint(g);
  g.generateTexture(key, w, h);
  g.destroy();
}

export class WeatherFx {
  private target: WeatherDecision = NO_WEATHER;
  private rainLevel = 0;
  private heavy = 0; // 굵은 비 정도(0~1)
  private snowLevel = 0;
  private windLevel = 0;
  private windTarget = 0;
  private toneAlpha = 0;
  private toneColor = 0x2a3f6b;

  private tone: Phaser.GameObjects.Rectangle;
  private rain: Drop[] = [];
  private snow: Drop[] = [];
  private leaves: Drop[] = [];
  private splashes: Splash[] = [];
  private splashNext = 0;
  private reduced: boolean;
  /** 실내(지하 승강장 등, ADR-120): 비·눈·바람 연출과 화면 톤을 끈다 */
  private indoor = false;
  private scale: number; // 파티클 수 배율(휴대폰은 줄인다)
  /** 통창만 보이는 실내(office_floor, T74): 비·눈·톤을 이 조각들 안에만 그린다. null 이면 화면 전체(야외) */
  private pieces: Rect[] | null = null;
  private pieceTones: Phaser.GameObjects.Rectangle[] = [];
  private winDensity = 1; // 창 면적이 작아서 입자 수를 면적 비로 줄이되 너무 성기지 않게 키운 배율
  private scene: Phaser.Scene;

  constructor(scene: Phaser.Scene, lowPower: boolean) {
    this.scene = scene;
    this.reduced = prefersReducedMotion();
    this.scale = this.reduced ? 0.15 : lowPower ? 0.65 : 1;

    makeTexture(scene, 'fx_rain', 1, 4, (g) => { g.fillStyle(0xbcd8ff, 1); g.fillRect(0, 0, 1, 4); });
    makeTexture(scene, 'fx_rain_h', 1, 5, (g) => { g.fillStyle(0x9fc4ff, 1); g.fillRect(0, 0, 1, 5); });
    makeTexture(scene, 'fx_snow', 2, 2, (g) => { g.fillStyle(0xffffff, 1); g.fillRect(0, 0, 2, 2); });
    makeTexture(scene, 'fx_splash', 3, 1, (g) => { g.fillStyle(0xd8e8ff, 1); g.fillRect(0, 0, 1, 1); g.fillRect(2, 0, 1, 1); });
    makeTexture(scene, 'fx_leaf_a', 3, 2, (g) => { g.fillStyle(0x8a6a3a, 1); g.fillRect(0, 0, 3, 2); g.fillStyle(0x6b4f2a, 1); g.fillRect(2, 1, 1, 1); });
    makeTexture(scene, 'fx_leaf_b', 2, 2, (g) => { g.fillStyle(0x7a8f4a, 1); g.fillRect(0, 0, 2, 2); });
    makeTexture(scene, 'fx_dust', 2, 1, (g) => { g.fillStyle(0xcfc6b4, 1); g.fillRect(0, 0, 2, 1); });

    this.tone = scene.add.rectangle(0, 0, W, H, this.toneColor, 0).setOrigin(0, 0).setDepth(DEPTH).setScrollFactor(1);
    const mk = (key: string, vis = false): Phaser.GameObjects.Image =>
      scene.add.image(0, 0, key).setOrigin(0, 0).setDepth(DEPTH + 1).setVisible(vis);
    for (let i = 0; i < HEAVY_CAP; i++) {
      const heavy = i >= RAIN_CAP; // 굵은 비에서만 더해지는 줄기는 더 길고 빠르다
      this.rain.push(this.drop(mk(heavy ? 'fx_rain_h' : 'fx_rain'), heavy ? 360 : 240));
    }
    for (let i = 0; i < SNOW_CAP; i++) this.snow.push(this.drop(mk('fx_snow'), 26));
    const leafKeys = ['fx_leaf_a', 'fx_leaf_b', 'fx_dust'];
    for (let i = 0; i < LEAF_CAP; i++) this.leaves.push(this.drop(mk(leafKeys[i % 3]), 0));
    for (let i = 0; i < SPLASH_CAP; i++) this.splashes.push({ img: mk('fx_splash'), until: 0 });
  }

  private drop(img: Phaser.GameObjects.Image, vy: number): Drop {
    return { img, vx: 0, vy, landY: 0, on: false, phase: Math.random() * Math.PI * 2 };
  }

  setIndoor(on: boolean): void {
    this.indoor = on;
    if (!on) return;
    for (const d of [...this.rain, ...this.snow, ...this.leaves]) d.img.setVisible(false); // 날아가던 입자도 바로 치운다
    for (const s of this.splashes) s.img.setVisible(false);
  }

  /** 통창 조각(null = 야외 전체). 바꾸면 날아가던 입자를 치워 새 영역에서 다시 시작한다 */
  setWindows(pieces: readonly Rect[] | null): void {
    this.pieceTones.forEach((r) => r.destroy());
    this.pieceTones = [];
    this.pieces = pieces && pieces.length ? pieces.map((p) => ({ ...p })) : null;
    for (const d of [...this.rain, ...this.snow, ...this.leaves]) { d.img.setVisible(false); d.piece = undefined; }
    for (const s of this.splashes) s.img.setVisible(false);
    if (this.pieces) {
      const area = this.pieces.reduce((n, p) => n + p.w * p.h, 0);
      this.winDensity = Math.min(1, Math.max(0.2, (area / (W * H)) * 6));
      this.pieceTones = this.pieces.map((p) => this.scene.add.rectangle(p.x, p.y, p.w, p.h, this.toneColor, 0).setOrigin(0, 0).setDepth(DEPTH).setVisible(false));
    }
  }

  set(decision: WeatherDecision): void {
    this.target = decision;
    this.windTarget = decision.windy ? 1 : 0;
    // 비가 바람 섞여 오면(굵은 비 포함) 기울기와 톤이 더 강하다
    if (decision.precip === 'heavy_rain') this.toneColor = 0x24365f;
    else if (decision.precip === 'rain') this.toneColor = 0x2a3f6b;
    else if (decision.precip === 'snow') this.toneColor = 0x8fa8d4;
  }

  /** 현재 켜진 파티클 수(성능 확인·테스트용) */
  activeCount(): number {
    return [...this.rain, ...this.snow, ...this.leaves].filter((d) => d.img.visible).length;
  }

  update(timeMs: number, deltaMs: number): void {
    const dt = Math.min(deltaMs, 50) / 1000; // 탭 복귀 직후 큰 delta로 튀지 않게
    const step = FADE_PER_SEC * dt;
    const approach = (cur: number, to: number): number => (cur < to ? Math.min(to, cur + step) : Math.max(to, cur - step));
    const p = this.indoor ? 'none' : this.target.precip;
    this.rainLevel = approach(this.rainLevel, p === 'rain' || p === 'heavy_rain' ? 1 : 0);
    this.heavy = approach(this.heavy, p === 'heavy_rain' ? 1 : 0);
    this.snowLevel = approach(this.snowLevel, p === 'snow' ? 1 : 0);
    this.windLevel = approach(this.windLevel, this.indoor ? 0 : this.windTarget);

    // 화면 톤: 비는 어둡고 푸르게, 눈은 살짝 밝고 차갑게. 사라질 때도 부드럽게 줄어든다
    const toneTarget = p === 'heavy_rain' ? 0.34 : p === 'rain' ? 0.2 : p === 'snow' ? 0.1 : 0;
    this.toneAlpha = approach(this.toneAlpha, toneTarget);
    const showTone = this.toneAlpha > 0.002;
    this.tone.setFillStyle(this.toneColor, this.toneAlpha).setVisible(showTone && !this.pieces);
    for (const r of this.pieceTones) r.setFillStyle(this.toneColor, this.toneAlpha).setVisible(showTone);

    const idle = this.rainLevel === 0 && this.snowLevel === 0 && this.windLevel === 0
      && !this.rain.some((d) => d.img.visible) && !this.snow.some((d) => d.img.visible) && !this.leaves.some((d) => d.img.visible);
    if (idle) return;

    const slant = 0.12 + 0.38 * this.windLevel + 0.1 * this.heavy; // 빗줄기 기울기(vx/vy)
    this.updateRain(dt, timeMs, slant);
    this.updateSnow(dt, timeMs);
    this.updateLeaves(dt, timeMs);
    this.updateSplashes(timeMs);
  }

  private spawnX(): number {
    return Math.floor(Math.random() * (W + 80)) - 40;
  }

  private updateRain(dt: number, now: number, slant: number): void {
    // 앞쪽 RAIN_CAP개는 보통 비, 뒤쪽은 굵은 비 전용 — 켜질 개수만큼만 새로 시작한다
    const k = this.scale * (this.pieces ? this.winDensity : 1);
    const rainOn = Math.round(RAIN_CAP * this.rainLevel * k);
    const heavyOn = Math.round((HEAVY_CAP - RAIN_CAP) * this.heavy * k);
    for (let i = 0; i < this.rain.length; i++) {
      const d = this.rain[i];
      const allowed = i < RAIN_CAP ? i < rainOn : i - RAIN_CAP < heavyOn;
      if (!d.img.visible) {
        if (!allowed) continue;
        d.on = true;
        d.img.setVisible(true);
        if (this.pieces) this.respawnInWindow(d, true);
        else {
          d.img.y = -Math.floor(Math.random() * H * 0.6);
          d.img.x = this.spawnX();
          d.landY = ROOF_Y + 8 + Math.floor(Math.random() * (H - ROOF_Y - 10));
        }
      }
      const fast = (i < RAIN_CAP ? 1 : 1.25) * (1 + 0.5 * this.heavy);
      const vy = d.vy * fast;
      d.img.y += vy * dt;
      d.img.x -= vy * slant * dt; // 오른쪽 바람: 왼쪽 아래로 흘러내림
      d.img.setPosition(Math.round(d.img.x), Math.round(d.img.y));
      if (d.piece && d.img.x < d.piece.x) d.img.x += d.piece.w; // 창 안에서 기울어 흐르다 왼쪽 끝을 넘으면 오른쪽에서 다시
      if (d.img.y >= d.landY) {
        if (!this.reduced && d.img.y < H && !d.piece) this.splash(d.img.x, d.landY, now);
        if (allowed) {
          if (this.pieces) this.respawnInWindow(d, false);
          else {
            d.img.y = -Math.floor(Math.random() * 40);
            d.img.x = this.spawnX();
            d.landY = ROOF_Y + 8 + Math.floor(Math.random() * (H - ROOF_Y - 10));
          }
        } else d.img.setVisible(false);
      }
    }
  }

  /** 창 조각 하나를 면적 비례로 골라 그 안 위쪽에서 떨어뜨리기 시작한다(처음엔 창 안 아무 높이에서). 창 아래 가장자리가 착지선 */
  private respawnInWindow(d: Drop, initial: boolean): void {
    const p = pickPiece(this.pieces ?? [], Math.random());
    if (!p) { d.img.setVisible(false); return; }
    d.piece = p;
    d.img.x = p.x + Math.floor(Math.random() * p.w);
    d.img.y = initial ? p.y + Math.floor(Math.random() * p.h) : p.y;
    d.landY = p.y + p.h - 2;
  }

  private splash(x: number, y: number, now: number): void {
    if (now < this.splashNext) return; // 프레임당 몇 개만
    const s = this.splashes.find((q) => !q.img.visible);
    if (!s) return;
    this.splashNext = now + 25;
    s.img.setPosition(Math.round(x), Math.round(y)).setVisible(true).setAlpha(0.8);
    s.until = now + 160;
  }

  private updateSplashes(now: number): void {
    for (const s of this.splashes) if (s.img.visible && now >= s.until) s.img.setVisible(false);
  }

  private updateSnow(dt: number, now: number): void {
    const on = Math.round(SNOW_CAP * this.snowLevel * this.scale * (this.pieces ? this.winDensity : 1));
    const drift = 40 * this.windLevel; // 바람이 불면 한쪽으로 쏠린다
    for (let i = 0; i < this.snow.length; i++) {
      const d = this.snow[i];
      if (!d.img.visible) {
        if (i >= on) continue;
        d.img.setVisible(true);
        if (this.pieces) this.respawnInWindow(d, true);
        else {
          d.img.y = Math.floor(Math.random() * H * 0.4) - 20;
          d.img.x = Math.floor(Math.random() * W);
        }
        d.vy = 20 + Math.random() * 18;
      }
      const sway = Math.sin(now / 700 + d.phase) * 14;
      d.img.y += d.vy * dt;
      d.img.x += (sway * dt) - drift * dt;
      d.img.setPosition(Math.round(d.img.x), Math.round(d.img.y));
      if (d.piece) { // 창 안: 아래 끝에 닿으면 위에서 다시, 옆으로 벗어나면 반대쪽으로
        const p = d.piece;
        if (d.img.x < p.x) d.img.x += p.w; else if (d.img.x >= p.x + p.w) d.img.x -= p.w;
        if (d.img.y >= p.y + p.h - 2) { if (i < on) this.respawnInWindow(d, false); else d.img.setVisible(false); }
        continue;
      }
      if (d.img.y > H) {
        if (i < on) { d.img.y = -2; d.img.x = Math.floor(Math.random() * (W + 40)); } else d.img.setVisible(false);
      }
      if (d.img.x < -4) d.img.x += W + 8;
    }
  }

  /** 바람: 잎·먼지 몇 개가 가끔 가로로 지나간다 */
  private updateLeaves(dt: number, now: number): void {
    const on = this.reduced || this.pieces ? 0 : Math.ceil(LEAF_CAP * this.windLevel * (this.scale >= 1 ? 1 : 0.5));
    for (let i = 0; i < this.leaves.length; i++) {
      const d = this.leaves[i];
      if (!d.img.visible) {
        if (i >= on || Math.random() > dt * 0.5) continue; // 하나가 지나간 뒤 한동안 쉬었다 나온다
        d.img.setVisible(true);
        d.img.x = -6;
        d.img.y = ROOF_Y + 10 + Math.random() * (H - ROOF_Y - 40);
        d.vy = 70 + Math.random() * 70; // 여기서 vy는 가로 속도
        d.phase = Math.random() * Math.PI * 2;
      }
      d.img.x += d.vy * dt;
      d.img.y += Math.sin(now / 260 + d.phase) * 18 * dt + 6 * dt;
      d.img.setPosition(Math.round(d.img.x), Math.round(d.img.y));
      if (d.img.x > W + 6 || d.img.y > H) d.img.setVisible(false);
    }
  }

  destroy(): void {
    this.tone.destroy();
    this.pieceTones.forEach((r) => r.destroy());
    for (const d of [...this.rain, ...this.snow, ...this.leaves]) d.img.destroy();
    for (const s of this.splashes) s.img.destroy();
  }
}

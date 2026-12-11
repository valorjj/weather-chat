import Phaser from 'phaser';
import { MAP_COLS, MAP_ROWS, TILE_SIZE } from '../assets/manifest';
import type { SignalState } from './signal';
import { TONES, toneAt, type Coord, type TimeOfDay, type Tone } from './timeOfDay';
import { CBD_LIT_CHANCE, bakedGlowKey, cbdWallVariant, litPixels, pickLit, windowsOf, type WindowRect } from './buildingLights';
import type { Rect } from './mapFeatures';
import { VEHICLE_LIGHTS, closeGaps, facing, lampX, paneIndexes } from './vehicleLights';

/**
 * 시간대 화면 연출 (ADR-101). 같은 맵 위에 ① 화면 전체 색 덧씌우기 ② 밤 불빛(버스·택시 창문·전조등·미등, 가로등·신호등 빛 번짐)을 그린다.
 * 모두 코드로 그린다(PixelLab 0). 색 덧씌우기는 날씨 연출(depth 100_000) 바로 아래, 불빛은 그보다도 아래지만 덧씌우기 위라
 * 어둠 속에서 빛난다. HTML UI(이름표·말풍선·현황판·채팅)는 캔버스 밖이라 어두워지지 않는다. 낮에는 불빛 객체를 숨겨 비용이 없다.
 */

const W = MAP_COLS * TILE_SIZE;
const H = MAP_ROWS * TILE_SIZE;
const TONE_DEPTH = 99_990; // 날씨 연출(100_000) 바로 아래: 비·눈은 어두워지지 않는다
const LIGHT_DEPTH = 99_995; // 덧씌우기 위 = 어둠 속에서 빛난다
const GLOW = 'tod_glow';
const LAMP = 'tod_lamp';
const WARM_WINDOW = [255, 226, 140]; // 창문 불빛 색(RGB)
const BUILDING_ALPHA = { big: 235, small: 165 }; // 빌딩 창문: 가게 진열창·문은 더 밝게, 위층 작은 창은 은은하게(픽셀 알파)
const BUILDING_SPRITE_ALPHA = 0.6; // 빌딩 줄 불빛 전체 세기(× 밤 정도)
const FADE_PER_SEC = 2.2; // 시간대 강제 전환·경계 보정이 이 속도로 따라간다

/** 신호등 불빛 번짐 색 (signal.ts의 currentSignal 색을 따른다) */
const SIGNAL_GLOW: Record<SignalState, number> = { green: 0x4dff8a, yellow: 0xffc933, red: 0xff4636 };
/** 신호등 그림(16x32) 안 램프 중심: 빨강·노랑·초록 */
const SIGNAL_LAMP: Record<SignalState, { x: number; y: number }> = { red: { x: 3, y: 6 }, yellow: { x: 8, y: 6 }, green: { x: 12, y: 6 } };
/** 가로등 그림(16x32) 안 등 머리 중심 */
const STREETLIGHT_HEAD = { x: 11, y: 6 };

interface VehicleEntry {
  overlay: Phaser.GameObjects.Image;
  head: Phaser.GameObjects.Image[];
  tail: Phaser.GameObjects.Image[];
  texKey: string;
}

export class TodFx {
  private tone: Phaser.GameObjects.Rectangle;
  private cur: Tone = { ...TONES.day };
  private target: Tone = { ...TONES.day };
  private lastCalc = -Infinity;
  private forced: TimeOfDay | null = null;
  private indoor = false;
  /** 통창만 보이는 실내(office_floor, T74): 하늘·밤 톤은 이 조각들 안에만 씌우고, 방 전체에는 약한 실내 톤만 씌운다. null 이면 야외 */
  private pieceTones: Phaser.GameObjects.Rectangle[] = [];
  private pieces: Rect[] | null = null;
  private vehicles = new Map<Phaser.GameObjects.Image, VehicleEntry>();
  private statics: { head: Phaser.GameObjects.Image; sig: boolean; px: number; py: number }[] = [];
  private paneTex = new Map<string, string | null>();
  /** 빌딩 줄 창문 불빛(ADR-101 ④): 그림별 창 목록 캐시(텍스처 로드 뒤 한 번), 현재 오버레이 */
  private windowCache = new Map<string, WindowRect[] | null>();
  private building: { src: Phaser.GameObjects.Image; texKey: string; seed: string; mask: string; overlay: Phaser.GameObjects.Image; litCount: number } | null = null;
  private buildingSeq = 0;

  constructor(private scene: Phaser.Scene, private coord: () => Coord) {
    TodFx.makeTextures(scene);
    this.tone = scene.add.rectangle(0, 0, W, H, 0xffffff, 0).setOrigin(0, 0).setDepth(TONE_DEPTH).setVisible(false);
  }

  /** 개발·데모 전용: 시간대를 고정한다(null = 실제 시각). 운영 빌드에서는 PlazaScene이 호출하지 않는다 */
  force(p: TimeOfDay | null): void {
    this.forced = p;
    this.lastCalc = -Infinity;
  }

  /** 실내(지하 승강장, ADR-120): 밤 불빛(가로등·창문·차량)은 없고 낮이 아닐 때만 화면을 14%(밤 기준) 어둡게 한다 */
  setIndoor(on: boolean): void {
    this.indoor = on;
    this.lastCalc = -Infinity;
  }

  /** 통창 조각(null = 야외). 조각마다 바깥 시간대 톤을 씌우는 사각형을 만든다 */
  setWindows(pieces: readonly Rect[] | null): void {
    this.pieceTones.forEach((r) => r.destroy());
    this.pieceTones = [];
    this.pieces = pieces && pieces.length ? pieces.map((p) => ({ ...p })) : null;
    if (this.pieces) this.pieceTones = this.pieces.map((p) => this.scene.add.rectangle(p.x, p.y, p.w, p.h, 0xffffff, 0).setOrigin(0, 0).setDepth(TONE_DEPTH).setVisible(false));
    this.lastCalc = -Infinity;
  }

  private static makeTextures(scene: Phaser.Scene): void {
    if (!scene.textures.exists(GLOW)) { // 4단 동심원: 도트 감성의 빛 번짐(64x64)
      const g = scene.make.graphics({ x: 0, y: 0 }, false);
      const rings: [number, number][] = [[32, 0.1], [26, 0.12], [19, 0.2], [12, 0.3], [6, 0.45]];
      for (const [r, a] of rings) { g.fillStyle(0xffffff, a); g.fillCircle(32, 32, r); }
      g.generateTexture(GLOW, 64, 64);
      g.destroy();
    }
    if (!scene.textures.exists(LAMP)) {
      const g = scene.make.graphics({ x: 0, y: 0 }, false);
      g.fillStyle(0xffffff, 1);
      g.fillRect(0, 0, 2, 2);
      g.generateTexture(LAMP, 2, 2);
      g.destroy();
    }
  }

  /** 창문 칸을 따뜻하게 칠한 오버레이 텍스처(차량 그림마다 한 번). 만들 수 없으면 null */
  private windowTexture(texKey: string, maxY: number): string | null {
    const have = this.paneTex.get(texKey);
    if (have !== undefined) return have;
    let name: string | null = null;
    try {
      const src = this.scene.textures.get(texKey).getSourceImage() as CanvasImageSource & { width: number; height: number };
      const w = src.width, h = src.height;
      const tmp = document.createElement('canvas');
      tmp.width = w; tmp.height = h;
      const c = tmp.getContext('2d');
      if (c && maxY > 0) {
        c.drawImage(src, 0, 0);
        const data = c.getImageData(0, 0, w, h).data;
        const out = c.createImageData(w, h);
        for (const idx of closeGaps(paneIndexes(data, w, h, maxY), w, h)) {
          out.data[idx * 4] = WARM_WINDOW[0]; out.data[idx * 4 + 1] = WARM_WINDOW[1]; out.data[idx * 4 + 2] = WARM_WINDOW[2]; out.data[idx * 4 + 3] = 255;
        }
        const tex = this.scene.textures.createCanvas(`tod_w_${texKey}`, w, h);
        tex?.context.putImageData(out, 0, 0);
        tex?.refresh();
        if (tex) name = `tod_w_${texKey}`;
      }
    } catch { name = null; }
    this.paneTex.set(texKey, name);
    return name;
  }

  private glow(tint: number, scale: number): Phaser.GameObjects.Image {
    return this.scene.add.image(0, 0, GLOW).setBlendMode(Phaser.BlendModes.ADD).setTint(tint).setScale(scale).setDepth(LIGHT_DEPTH).setVisible(false);
  }

  /** 가로등·신호등 그림 목록(맵을 바꾸면 다시 부른다). 신호등은 name이 traffic_light* 인 것 */
  setStatics(items: { img: Phaser.GameObjects.Image; kind: 'streetlight' | 'signal'; /** 등 머리 위치(그림 안 px). 없으면 가로등 그림 기준 */ head?: { x: number; y: number } }[]): void {
    for (const s of this.statics) s.head.destroy();
    this.statics = items.map((it) => {
      const sig = it.kind === 'signal';
      const head = this.glow(sig ? SIGNAL_GLOW.red : 0xffc766, sig ? 0.5 : 1.0);
      const p = sig ? SIGNAL_LAMP.red : it.head ?? STREETLIGHT_HEAD;
      head.setData('img', it.img);
      return { head, sig, px: p.x, py: p.y };
    });
  }

  /** 그림에서 창문 칸을 찾아 목록으로 캐시한다(그림당 한 번). 읽을 수 없으면 null */
  private windowsFor(texKey: string): WindowRect[] | null {
    const have = this.windowCache.get(texKey);
    if (have !== undefined) return have;
    let rects: WindowRect[] | null = null;
    try {
      const src = this.scene.textures.get(texKey).getSourceImage() as CanvasImageSource & { width: number; height: number };
      const tmp = document.createElement('canvas');
      tmp.width = src.width; tmp.height = src.height;
      const c = tmp.getContext('2d');
      if (c) {
        c.drawImage(src, 0, 0);
        rects = windowsOf(texKey, c.getImageData(0, 0, src.width, src.height).data, src.width, src.height);
      }
    } catch { rects = null; }
    this.windowCache.set(texKey, rects);
    return rects;
  }

  private dropBuilding(): void {
    if (!this.building) return;
    const name = this.building.overlay.texture.key;
    this.building.overlay.destroy();
    if (name.startsWith('tod_b_')) this.scene.textures.remove(name);
    this.building = null;
  }

  /** 빌딩 줄 그림(street_row*)에 밤 창문 불빛을 붙인다. 같은 그림·같은 장소면 그대로 두고, 바뀌면 새로 만든다. null이면 뗀다.
   * 어떤 창이 켜질지는 장소 id(seed)와 창 위치로 정해진다(같은 방 = 같은 모습). 켜진 창 수를 돌려준다(확인용) */
  setBuilding(img: Phaser.GameObjects.Image | null, seed: string, mask: { x: number; y: number; w: number; h: number } | null = null): number {
    if (!img || !img.active) { this.dropBuilding(); return 0; }
    const texKey = img.texture.key;
    const b = this.building;
    const maskKey = mask ? `${mask.x},${mask.y},${mask.w},${mask.h}` : '';
    if (b && b.src === img && b.texKey === texKey && b.seed === seed && b.mask === maskKey) return b.litCount;
    this.dropBuilding();
    const baked = bakedGlowKey(texKey); // 구운 덧그림이 있는 외벽(hanok_old_town): 이름판 자리는 도구가 마스크했으니 창 계산·mask 가 필요 없다
    if (baked && this.scene.textures.exists(baked)) {
      const overlay = this.scene.add.image(img.x, img.y, baked).setOrigin(0, 0).setBlendMode(Phaser.BlendModes.ADD).setDepth(LIGHT_DEPTH).setVisible(false);
      this.building = { src: img, texKey, seed, mask: maskKey, overlay, litCount: 1 };
      return 1;
    }
    const rects = this.windowsFor(texKey);
    if (!rects || rects.length === 0) return 0;
    // 이름판(ADR-119)이 가리는 창은 켜지 않는다: 판 위로 창 불빛이 번지지 않게. 그림 좌표로 바꿔 겹치는 창을 끈다
    const lit = pickLit(rects, seed, cbdWallVariant(texKey) !== null ? CBD_LIT_CHANCE : undefined).map((on, i) => {
      if (!on || !mask) return on;
      const r = rects[i];
      const mx0 = mask.x - img.x, my0 = mask.y - img.y;
      return !(r.x0 < mx0 + mask.w && r.x1 + 1 > mx0 && r.y0 < my0 + mask.h && r.y1 + 1 > my0);
    });
    const w = img.width, h = img.height;
    const out = new Uint8ClampedArray(w * h * 4);
    for (const p of litPixels(rects, lit, w)) {
      const k = p.idx * 4;
      out[k] = WARM_WINDOW[0]; out[k + 1] = WARM_WINDOW[1]; out[k + 2] = WARM_WINDOW[2];
      out[k + 3] = p.big ? BUILDING_ALPHA.big : BUILDING_ALPHA.small;
    }
    const name = `tod_b_${texKey}_${++this.buildingSeq}`;
    const tex = this.scene.textures.createCanvas(name, w, h);
    if (!tex) return 0;
    tex.context.putImageData(new ImageData(out, w, h), 0, 0);
    tex.refresh();
    const overlay = this.scene.add.image(img.x, img.y, name).setOrigin(0, 0).setBlendMode(Phaser.BlendModes.ADD).setDepth(LIGHT_DEPTH).setVisible(false);
    const litCount = lit.filter(Boolean).length;
    this.building = { src: img, texKey, seed, mask: maskKey, overlay, litCount };
    return litCount;
  }

  /** 켜진 빌딩 창 수(개발 확인용) */
  get buildingLit(): number { return this.building?.litCount ?? 0; }

  /** 지금 불빛 세기(0~1) */
  get light(): number { return this.cur.light; }
  /** 곧 도달할 불빛 세기(페이드 중이 아니라 목표값). 동물처럼 밤이냐 아니냐만 필요한 쪽이 쓴다 */
  get targetLight(): number { return this.target.light; }

  update(deltaMs: number, nowMs: number, vehicles: readonly Phaser.GameObjects.Image[], signal: SignalState): void {
    if (nowMs - this.lastCalc > 1000) { // 톤 목표는 초당 한 번만 계산
      this.lastCalc = nowMs;
      const c = this.coord();
      this.target = this.forced ? { ...TONES[this.forced] } : toneAt(nowMs, c.lat, c.lon);
      if (this.indoor) this.target = indoorTone(this.target);
    }
    const k = 1 - Math.exp(-FADE_PER_SEC * Math.min(deltaMs, 100) / 1000);
    this.cur = approachTone(this.cur, this.target, k);
    const on = this.cur.alpha > 0.003;
    if (this.pieces) { // 실내: 바깥 톤은 창에만, 방 전체에는 약한 실내 조명 톤(불빛 세기에 비례)
      for (const r of this.pieceTones) { r.setVisible(on); if (on) r.setFillStyle(this.cur.color, this.cur.alpha); }
      const roomA = INDOOR_NIGHT_ALPHA * this.cur.light;
      this.tone.setVisible(roomA > 0.003);
      if (roomA > 0.003) this.tone.setFillStyle(INDOOR_COLOR, roomA);
    } else {
      this.tone.setVisible(on);
      if (on) this.tone.setFillStyle(this.cur.color, this.cur.alpha);
    }

    const lv = this.cur.light;
    const lit = lv > 0.02;
    this.syncVehicles(vehicles, lit, lv);
    if (this.building) {
      const bo = this.building.overlay;
      const show = lit && this.building.src.active;
      bo.setVisible(show);
      if (show) bo.setPosition(this.building.src.x, this.building.src.y).setAlpha(BUILDING_SPRITE_ALPHA * lv);
    }
    for (const s of this.statics) {
      const img = s.head.getData('img') as Phaser.GameObjects.Image | undefined;
      if (!lit || !img || !img.active) { s.head.setVisible(false); continue; }
      if (s.sig) {
        s.head.setTint(SIGNAL_GLOW[signal]);
        const p = SIGNAL_LAMP[signal];
        s.head.setPosition(img.x + p.x, img.y + p.y).setAlpha(0.85 * lv);
      } else {
        s.head.setPosition(img.x + s.px, img.y + s.py).setAlpha(0.7 * lv);
      }
      s.head.setVisible(true);
    }
  }

  private syncVehicles(imgs: readonly Phaser.GameObjects.Image[], lit: boolean, lv: number): void {
    const alive = new Set(imgs);
    for (const [img, e] of this.vehicles) {
      if (!alive.has(img) || !img.active) { this.dropEntry(e); this.vehicles.delete(img); }
    }
    for (const img of imgs) {
      const texKey = img.texture.key;
      const spec = VEHICLE_LIGHTS[texKey];
      if (!spec) continue;
      let e = this.vehicles.get(img);
      if (e && e.texKey !== texKey) { this.dropEntry(e); this.vehicles.delete(img); e = undefined; } // 택시는 정면↔옆모습으로 그림이 바뀐다
      if (!e) {
        if (!lit) continue; // 낮에는 만들지도 않는다
        e = this.makeEntry(texKey, spec.head.length, spec.tail.length, spec.maxY);
        this.vehicles.set(img, e);
      }
      const show = lit && img.visible;
      e.overlay.setVisible(show && e.overlay.texture.key !== '__MISSING');
      e.head.forEach((g) => g.setVisible(show));
      e.tail.forEach((g) => g.setVisible(show));
      if (!show) continue;
      const w = img.width, flip = img.flipX, dir = facing(flip);
      e.overlay.setPosition(img.x, img.y).setOrigin(0, 0).setFlipX(flip).setAlpha(0.7 * lv);
      spec.head.forEach((l, i) => {
        e!.head[i].setPosition(img.x + lampX(l, w, flip) + dir * 5, img.y + l.y).setAlpha(0.75 * lv);
      });
      spec.tail.forEach((l, i) => {
        e!.tail[i].setPosition(img.x + lampX(l, w, flip) - dir * 1, img.y + l.y).setAlpha(0.65 * lv);
      });
    }
  }

  private makeEntry(texKey: string, nHead: number, nTail: number, maxY: number): VehicleEntry {
    const wt = this.windowTexture(texKey, maxY);
    const overlay = this.scene.add.image(0, 0, wt ?? LAMP).setBlendMode(Phaser.BlendModes.ADD).setDepth(LIGHT_DEPTH).setVisible(false);
    if (!wt) overlay.setAlpha(0);
    const head = Array.from({ length: nHead }, () => this.glow(0xfff0b8, 0.42));
    const tail = Array.from({ length: nTail }, () => this.glow(0xff3b2a, 0.24));
    return { overlay, head, tail, texKey };
  }

  private dropEntry(e: VehicleEntry): void {
    e.overlay.destroy();
    e.head.forEach((g) => g.destroy());
    e.tail.forEach((g) => g.destroy());
  }

  destroy(): void {
    this.tone.destroy();
    this.pieceTones.forEach((r) => r.destroy());
    for (const e of this.vehicles.values()) this.dropEntry(e);
    this.vehicles.clear();
    for (const s of this.statics) s.head.destroy();
    this.statics = [];
    this.dropBuilding();
  }
}

/** 실내 톤: 밤 기준 14%, 저녁·아침은 불빛 세기에 비례해 약하게. 불빛 세기는 0(가로등·창문·차량 불빛 없음). R17 §17.5 */
export const INDOOR_NIGHT_ALPHA = 0.14;
export const INDOOR_COLOR = 0x0e142e;
export function indoorTone(t: Tone): Tone {
  return { color: INDOOR_COLOR, alpha: INDOOR_NIGHT_ALPHA * t.light, light: 0 };
}

/** 현재 톤을 목표 톤으로 k(0~1)만큼 다가간다. 낮(alpha 0)에서 시작하면 색은 목표 색으로 바로 맞춰 칙칙한 중간색을 막는다 */
export function approachTone(cur: Tone, to: Tone, k: number): Tone {
  const snapColor = cur.alpha < 0.01;
  const ch = (s: number): number => {
    const a = (cur.color >> s) & 255, b = (to.color >> s) & 255;
    if (to.alpha < 0.01) return a; // 낮으로 돌아갈 땐 색을 그대로 두고 투명도만 줄인다
    return snapColor ? b : Math.round(a + (b - a) * k);
  };
  const step = (a: number, b: number): number => (Math.abs(b - a) < 0.002 ? b : a + (b - a) * k);
  return { color: (ch(16) << 16) | (ch(8) << 8) | ch(0), alpha: step(cur.alpha, to.alpha), light: step(cur.light, to.light) };
}

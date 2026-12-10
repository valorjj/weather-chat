import Phaser from 'phaser';
import type { Rect } from './mapFeatures';
import { layoutPlaceSign, type PlaceSignInfo } from './placeSign';
import { canvasMeasure, paintPlaceSign, waitForSignFont } from './placeSignDraw';

/**
 * 맵의 place_sign 슬롯(ADR-086·087 / R7)에 장소 이름판을 거는 Phaser 쪽 얇은 껍데기.
 * 판은 슬롯의 아래 가운데에 붙고(내용이 크면 위로 자란다), 깊이는 슬롯 아래 가장자리 y라서
 * 장식 그림처럼 판 뒤쪽 칸을 걷는 캐릭터는 가려진다(ADR-046). 장소 정보가 없으면 아무것도 그리지 않는다.
 */
export class PlaceSignView {
  private img: Phaser.GameObjects.Image | null = null;
  private key: string | null = null;
  private seq = 0;
  private current: PlaceSignInfo | null = null;
  /** 가장 최근에 그린 판의 크기(테스트·캡처 확인용) */
  lastSize: { w: number; h: number } | null = null;

  constructor(private readonly scene: Phaser.Scene, private readonly slot: Rect) {}

  /** 장소가 바뀌면 다시 부른다. null이면 판을 내린다 */
  async set(info: PlaceSignInfo | null): Promise<void> {
    this.current = info;
    const mine = ++this.seq;
    if (!info) { this.clear(); return; }
    await waitForSignFont();
    if (mine !== this.seq || !this.scene.sys?.isActive()) return; // 더 새로운 요청이 있거나 장면이 끝남
    const layout = layoutPlaceSign(info, canvasMeasure, this.slot.h);
    const key = `place_sign_${mine}`;
    const tex = this.scene.textures.createCanvas(key, layout.w, layout.h);
    if (!tex) return;
    paintPlaceSign(tex.getContext(), layout);
    tex.refresh();
    this.clear();
    this.key = key;
    this.lastSize = { w: layout.w, h: layout.h };
    const x = this.slot.x + Math.floor((this.slot.w - layout.w) / 2);
    const y = this.slot.y + this.slot.h - layout.h;
    this.img = this.scene.add.image(x, y, key).setOrigin(0, 0).setDepth(this.slot.y + this.slot.h);
  }

  get info(): PlaceSignInfo | null { return this.current; }

  private clear(): void {
    this.img?.destroy();
    this.img = null;
    if (this.key && this.scene.textures.exists(this.key)) this.scene.textures.remove(this.key);
    this.key = null;
    this.lastSize = null;
  }
}

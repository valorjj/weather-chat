import Phaser from 'phaser';
import type { Rect } from './mapFeatures';
import { layoutPlaceSign, type PlaceSignInfo } from './placeSign';
import { canvasMeasure, paintPlaceSign, waitForSignFont } from './placeSignDraw';

/**
 * 맵의 place_sign 슬롯(ADR-086·087 / R7)에 장소 이름판을 거는 Phaser 쪽 얇은 껍데기.
 * 판은 슬롯의 아래 가운데에 붙고(구·시는 기둥 2개에 매단 파란 도로 표지판, ADR-103)(내용이 크면 위로 자란다), 깊이는 슬롯 아래 가장자리 y라서
 * 장식 그림처럼 판 뒤쪽 칸을 걷는 캐릭터는 가려진다(ADR-046). 장소 정보가 없으면 아무것도 그리지 않는다.
 */
export class PlaceSignView {
  private img: Phaser.GameObjects.Image | null = null;
  private key: string | null = null;
  /** 밤 반사 덧그림(구·시 표지판 면만, 어둠 덧씌우기 위에 얹는다 — ADR-103). 역 이름판은 없음 */
  private litImg: Phaser.GameObjects.Image | null = null;
  private litKey: string | null = null;
  private night = 0;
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
    let layout: ReturnType<typeof layoutPlaceSign>;
    try { layout = layoutPlaceSign(info, canvasMeasure, this.slot.h); } catch (e) { this.clear(); console.error('이름판 레이아웃 실패', e); return; } // 이전 장소 판이 남지 않게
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
    if (layout.kind === 'area') {
      const lkey = `place_sign_lit_${mine}`;
      const lit = layoutPlaceSign(info, canvasMeasure, this.slot.h, true);
      const ltex = this.scene.textures.createCanvas(lkey, lit.w, lit.h);
      if (ltex) {
        paintPlaceSign(ltex.getContext(), lit);
        ltex.refresh();
        this.litKey = lkey;
        this.litImg = this.scene.add.image(x, y, lkey).setOrigin(0, 0).setDepth(99_994); // 어둠(99_990) 바로 위, 불빛(99_995) 아래
        this.applyNight();
      }
    }
  }

  /** 밤 불빛 세기(0~1, TodFx.light). 낮이면 반사 덧그림은 숨는다 */
  setNight(level: number): void {
    this.night = level;
    this.applyNight();
  }

  private applyNight(): void {
    this.litImg?.setVisible(this.night > 0.02).setAlpha(Math.min(0.6, this.night * 0.6));
  }

  get info(): PlaceSignInfo | null { return this.current; }

  private clear(): void {
    this.img?.destroy();
    this.img = null;
    this.litImg?.destroy();
    this.litImg = null;
    if (this.litKey && this.scene.textures.exists(this.litKey)) this.scene.textures.remove(this.litKey);
    this.litKey = null;
    if (this.key && this.scene.textures.exists(this.key)) this.scene.textures.remove(this.key);
    this.key = null;
    this.lastSize = null;
  }
}

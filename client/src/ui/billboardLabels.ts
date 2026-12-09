import { BILLBOARD_H, billboardLabels, type BillboardFrame } from '../game/billboard';
import { displayScale } from '../game/viewScale';
import { byId, el } from './dom';

/**
 * 전광판 숫자 아래 글자 라벨 '기온'·'체감온도' (ADR-068). 한글이 도트 비트맵으로는 못 그려지고 확대로 뭉개지므로
 * 이름표처럼 #labels 위 DOM 오버레이(갈무리 폰트)로 그린다. 위치만 화면 배율에 맞추고 글자 크기는 그대로 둔다.
 */
export class BillboardLabels {
  private layer = byId('labels');
  private scale = 2;
  private stageW = Infinity;
  private nodes: HTMLElement[] = [];
  private frame: BillboardFrame | null = null;

  constructor(private origin: { x: number; y: number }) {
    const measure = (): void => {
      const w = this.layer.getBoundingClientRect().width;
      this.stageW = w || Infinity;
      this.scale = displayScale(w);
      this.place();
    };
    measure();
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(measure).observe(this.layer);
  }

  set(frame: BillboardFrame): void {
    this.frame = frame;
    this.nodes.forEach((n) => n.remove());
    this.nodes = billboardLabels(frame).map((l) => {
      const n = el('div', { class: 'bb-label', text: l.text });
      n.style.color = l.color;
      n.dataset.cx = String(l.cx);
      this.layer.append(n);
      return n;
    });
    this.place();
  }

  /** 글자 크기: 데스크톱(2배) 10px, 폰(0.8배 안팎)은 8px로 줄여 전광판 폭 안에 들어가게 한다 */
  private fontPx(): number { return Math.max(8, Math.min(10, Math.round(this.scale * 5))); }

  private place(): void {
    if (!this.frame) return;
    const y = (this.origin.y + BILLBOARD_H) * this.scale + 1;
    const fs = this.fontPx();
    // 가운데 x를 구해 스테이지 안으로 밀고, 이웃 라벨과 겹치면 왼쪽 것을 더 왼쪽으로 민다
    const boxes = this.nodes.map((n) => {
      n.style.fontSize = `${fs}px`;
      const w = n.offsetWidth;
      const cx = (this.origin.x + Number(n.dataset.cx)) * this.scale;
      return { n, w, cx: Math.min(Math.max(cx, w / 2), this.stageW - w / 2) };
    });
    for (let i = boxes.length - 2; i >= 0; i--) {
      const limit = boxes[i + 1].cx - boxes[i + 1].w / 2 - 2 - boxes[i].w / 2;
      if (boxes[i].cx > limit) boxes[i].cx = limit;
    }
    for (const b of boxes) b.n.style.transform = `translate(${Math.round(b.cx)}px, ${Math.round(y)}px) translateX(-50%)`;
  }
}

import { BILLBOARD_LABEL_BOTTOM, BILLBOARD_LABEL_TOP, billboardLabels, type BillboardFrame } from '../game/billboard';
import { displayScale } from '../game/viewScale';
import { byId, el } from './dom';

/**
 * 전광판 안 글자 라벨 '기온'·'체감온도' (ADR-068·072). 한글이 도트 비트맵으로는 못 그려지고 확대로 뭉개지므로
 * #labels 위 DOM 오버레이(갈무리 폰트)로 전광판 테두리 안쪽 아래 띠에 정확히 얹는다. 위치는 화면 배율에 맞추고
 * 글자 크기는 배율에 따라 8~11px 정수로 고른다(띠 폭·높이 안에 들어가도록).
 */
export class BillboardLabels {
  private layer = byId('labels');
  private scale = 2;
  private nodes: HTMLElement[] = [];
  private frame: BillboardFrame | null = null;

  constructor(private origin: { x: number; y: number }) {
    const measure = (): void => {
      const w = this.layer.getBoundingClientRect().width;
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

  /** 글자 크기: 데스크톱(2배) 11px(Galmuri11 원본 크기), 배율이 작을수록 줄여 8px까지 (칸 폭 50 원본 px 안에 들어가게) */
  private fontPx(): number { return Math.max(8, Math.min(11, Math.round(this.scale * 5.5))); }

  private place(): void {
    if (!this.frame) return;
    const fs = this.fontPx();
    const bandTop = (this.origin.y + BILLBOARD_LABEL_TOP) * this.scale;
    const bandH = (BILLBOARD_LABEL_BOTTOM - BILLBOARD_LABEL_TOP) * this.scale;
    for (const n of this.nodes) {
      n.style.fontSize = `${fs}px`;
      n.style.height = `${Math.round(bandH)}px`;
      n.style.lineHeight = `${Math.round(bandH)}px`;
      const cx = (this.origin.x + Number(n.dataset.cx)) * this.scale;
      n.style.transform = `translate(${Math.round(cx)}px, ${Math.round(bandTop)}px) translateX(-50%)`;
    }
  }
}

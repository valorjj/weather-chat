import { clampLabel, displayScale } from '../game/viewScale';
import { byId, el } from './dom';

export const BUBBLE_MS = 4000;

interface Label { root: HTMLElement; name: HTMLElement; bubble: HTMLElement | null; timer?: number; w: number; h: number }

/**
 * 캐릭터 이름표·말풍선: 캔버스 위 DOM 오버레이. 한글이 확대로 뭉개지지 않도록
 * Phaser 텍스트 대신 DOM으로 그린다. 좌표는 게임(원본) 픽셀, 캐릭터 머리 위 기준.
 * 캔버스가 화면 폭에 맞춰 줄어들면(ADR-034) 위치만 배율에 맞추고 글자 크기는 그대로 둬서 읽을 수 있게 한다.
 * 말풍선이 스테이지 밖으로 잘리지 않도록 가장자리에서 안쪽으로 민다.
 */
export class EntityLabels {
  private layer = byId('labels');
  private items = new Map<string, Label>();
  private scale = 2; // 원본 픽셀 → 화면 CSS 픽셀
  private stageW = Infinity;
  private stageH = Infinity;

  constructor() {
    const measure = (): void => {
      const r = this.layer.getBoundingClientRect();
      this.stageW = r.width || Infinity;
      this.stageH = r.height || Infinity;
      this.scale = displayScale(r.width);
    };
    measure();
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(measure).observe(this.layer);
  }

  add(id: string, nickname: string, isMe: boolean): void {
    this.remove(id);
    const name = el('div', { class: `name${isMe ? ' me' : ''}`, text: nickname });
    const root = el('div', { class: 'label' }, [name]);
    this.layer.append(root);
    const item: Label = { root, name, bubble: null, w: 0, h: 0 };
    this.items.set(id, item);
    this.measure(item);
  }

  remove(id: string): void {
    const l = this.items.get(id);
    if (!l) return;
    window.clearTimeout(l.timer);
    l.root.remove();
    this.items.delete(id);
  }

  clear(): void { [...this.items.keys()].forEach((id) => this.remove(id)); }

  /** 이름표를 잠깐 강조(채팅 기록의 닉네임을 눌렀을 때). 없는 캐릭터면 false */
  highlight(id: string): boolean {
    const l = this.items.get(id);
    if (!l) return false;
    l.name.classList.remove('flash');
    void l.name.offsetWidth; // 애니메이션 재시작
    l.name.classList.add('flash');
    window.setTimeout(() => l.name.classList.remove('flash'), 1600);
    return true;
  }

  /** (x, y) = 캐릭터 머리 위 중앙(게임 픽셀) */
  setPosition(id: string, x: number, y: number): void {
    const l = this.items.get(id);
    if (!l) return;
    const p = clampLabel(x * this.scale, y * this.scale, l.w, l.h, this.stageW, this.stageH);
    l.root.style.transform = `translate(${Math.round(p.x)}px, ${Math.round(p.y)}px) translateY(-100%)`;
  }

  /** 새 말풍선은 이전 것을 대체하고 4초 후 사라진다 */
  showBubble(id: string, text: string): void {
    const l = this.items.get(id);
    if (!l) return;
    window.clearTimeout(l.timer);
    l.bubble?.remove();
    const bubble = el('div', { class: 'bubble', text });
    l.root.prepend(bubble);
    l.bubble = bubble;
    this.measure(l);
    l.timer = window.setTimeout(() => { bubble.remove(); l.bubble = null; this.measure(l); }, BUBBLE_MS);
  }

  /** 묶음의 최대 폭·높이를 한 번만 재서 캐시한다(프레임마다 레이아웃을 읽지 않기 위해) */
  private measure(l: Label): void {
    l.w = Math.max(l.name.offsetWidth, l.bubble?.offsetWidth ?? 0);
    l.h = l.root.offsetHeight;
  }
}

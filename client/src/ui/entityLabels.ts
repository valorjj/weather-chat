import { byId, el } from './dom';

const ZOOM = 2; // main.ts의 zoom과 동일
export const BUBBLE_MS = 4000;

interface Label { root: HTMLElement; name: HTMLElement; bubble: HTMLElement | null; timer?: number }

/**
 * 캐릭터 이름표·말풍선: 캔버스 위 DOM 오버레이. 한글이 2배 확대로 뭉개지지 않도록
 * Phaser 텍스트 대신 DOM으로 그린다. 좌표는 게임(원본) 픽셀, 캐릭터 머리 위 기준.
 */
export class EntityLabels {
  private layer = byId('labels');
  private items = new Map<string, Label>();

  add(id: string, nickname: string, isMe: boolean): void {
    this.remove(id);
    const name = el('div', { class: `name${isMe ? ' me' : ''}`, text: nickname });
    const root = el('div', { class: 'label' }, [name]);
    this.layer.append(root);
    this.items.set(id, { root, name, bubble: null });
  }

  remove(id: string): void {
    const l = this.items.get(id);
    if (!l) return;
    window.clearTimeout(l.timer);
    l.root.remove();
    this.items.delete(id);
  }

  clear(): void { [...this.items.keys()].forEach((id) => this.remove(id)); }

  /** (x, y) = 캐릭터 머리 위 중앙(게임 픽셀) */
  setPosition(id: string, x: number, y: number): void {
    const l = this.items.get(id);
    if (l) l.root.style.transform = `translate(${Math.round(x * ZOOM)}px, ${Math.round(y * ZOOM)}px) translateY(-100%)`;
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
    l.timer = window.setTimeout(() => { bubble.remove(); l.bubble = null; }, BUBBLE_MS);
  }
}

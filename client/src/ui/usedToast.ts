import { byId, el, isModalOpen } from './dom';

const SHOW_MS = 4500;
const GAP_MS = 500;
const MAX_QUEUE = 3; // 한꺼번에 여러 개가 오르면 앞의 몇 개만 차례로 보여 준다(횟수는 이미 기록됨)

/** '내 제보가 쓰였어요' 알림 대기열 (ADR-131). 한 번에 하나, 모달이 열려 있으면 닫힐 때까지 기다린다 */
export class UsedToast {
  private root = byId('used-toast');
  private queue: string[] = [];
  private busy = false;

  push(text: string): void {
    if (this.queue.length >= MAX_QUEUE) return;
    this.queue.push(text);
    this.pump();
  }

  private pump(): void {
    if (this.busy || !this.queue.length) return;
    if (isModalOpen()) { this.busy = true; window.setTimeout(() => { this.busy = false; this.pump(); }, 500); return; }
    this.busy = true;
    const text = this.queue.shift() as string;
    this.root.replaceChildren(el('span', { class: 'ut-star', text: '★', attrs: { 'aria-hidden': 'true' } }), el('span', { class: 'ut-text', text }));
    this.root.hidden = false;
    window.setTimeout(() => {
      this.root.hidden = true;
      window.setTimeout(() => { this.busy = false; this.pump(); }, GAP_MS);
    }, SHOW_MS);
  }
}

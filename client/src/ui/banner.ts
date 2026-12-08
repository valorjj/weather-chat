import { byId, el } from './dom';

/** 상단 배너: 관람 모드 안내 / 연결 종료 안내 */
export class Banner {
  private root = byId('banner');

  hide(): void { this.root.hidden = true; this.root.replaceChildren(); }

  showSpectator(playerCount: number, capacity: number, seatAvailable: boolean, onPromote: () => void): void {
    const kids: (HTMLElement | string)[] = [
      el('span', { text: `정원이 가득 찼어요 (${playerCount}/${capacity}) — 지켜보는 중` }),
    ];
    if (seatAvailable) {
      const b = el('button', { class: 'btn primary small', text: '입장하기', attrs: { type: 'button' } });
      b.addEventListener('click', () => { b.blur(); onPromote(); });
      kids.push(b);
    }
    this.root.className = 'spectator';
    this.root.replaceChildren(...kids);
    this.root.hidden = false;
  }

  showFatal(message: string): void {
    const b = el('button', { class: 'btn small', text: '새로고침', attrs: { type: 'button' } });
    b.addEventListener('click', () => location.reload());
    this.root.className = 'fatal';
    this.root.replaceChildren(el('span', { text: message }), b);
    this.root.hidden = false;
  }
}

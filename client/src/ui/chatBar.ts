import { byId, isTouchPrimary } from './dom';
import { reportShortcutLabel } from './shortcuts';

export const CHAT_MAX = 40;

/** 캔버스 아래 채팅 입력줄 + 제보하기 버튼 */
export class ChatBar {
  private form = byId<HTMLFormElement>('chat-bar');
  private input = byId<HTMLInputElement>('chat-input');
  private reportBtn = byId<HTMLButtonElement>('report-btn');

  private lookBtn = byId<HTMLButtonElement>('look-btn');

  constructor(onSend: (text: string) => void, onReport: () => void, onLook: () => void = () => undefined) {
    this.input.maxLength = CHAT_MAX;
    this.setMode('disabled');
    this.form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      const t = this.input.value.trim();
      if (!t) return;
      onSend(t);
      this.input.value = '';
    });
    this.input.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape') this.input.blur();
    });
    if (!isTouchPrimary()) {
      const nav = navigator as Navigator & { userAgentData?: { platform?: string } };
      this.reportBtn.title = `제보하기 (${reportShortcutLabel(nav.userAgentData?.platform ?? navigator.platform ?? '')})`;
    }
    this.reportBtn.addEventListener('click', () => { this.reportBtn.blur(); onReport(); });
    this.lookBtn.addEventListener('click', () => { this.lookBtn.blur(); onLook(); });
  }

  setMode(mode: 'player' | 'spectator' | 'disabled'): void {
    const on = mode === 'player';
    this.input.disabled = !on;
    byId<HTMLButtonElement>('chat-send').disabled = !on;
    this.input.placeholder = on
      ? (isTouchPrimary() ? '채팅 (최대 40자)' : '채팅 (/ 로 열기, Enter로 전송, 최대 40자)')
      : mode === 'spectator' ? '관람 중에는 채팅할 수 없어요' : '입장 후 채팅할 수 있어요';
    this.reportBtn.disabled = mode === 'disabled';
    this.lookBtn.disabled = mode === 'disabled';
  }

  focus(): void { if (!this.input.disabled) this.input.focus(); }
}

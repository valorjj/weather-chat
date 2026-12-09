import { byId, isTouchPrimary } from './dom';
import { showToast } from './toast';
import { reportShortcutLabel } from './shortcuts';

export const CHAT_MAX = 40;

/** 캔버스 아래 채팅 입력줄(채팅 전용) + 광장 위에 겹친 날씨 제보·꾸미기 픽셀 버튼 (ADR-061) */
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
      const label = reportShortcutLabel(nav.userAgentData?.platform ?? navigator.platform ?? '');
      this.reportBtn.title = `날씨 제보 (${label})`;
      byId('report-key').textContent = label;
    }
    this.reportBtn.addEventListener('click', () => { this.reportBtn.blur(); onReport(); });
    this.lookBtn.addEventListener('click', () => {
      this.lookBtn.blur();
      // 입장 전에는 disabled 대신 흐리게만 두고, 누르면 안내한다
      if (this.lookBtn.getAttribute('aria-disabled') === 'true') { showToast('입장하면 꾸미기를 쓸 수 있어요'); return; }
      onLook();
    });
  }

  setMode(mode: 'player' | 'spectator' | 'disabled'): void {
    const on = mode === 'player';
    this.input.disabled = !on;
    byId<HTMLButtonElement>('chat-send').disabled = !on;
    this.input.placeholder = on
      ? (isTouchPrimary() ? '채팅 (최대 40자)' : '채팅 (/ 로 열기, Enter로 전송, 최대 40자)')
      : mode === 'spectator' ? '관람 중에는 채팅할 수 없어요' : '입장 후 채팅할 수 있어요';
    this.reportBtn.disabled = mode === 'disabled';
    this.lookBtn.setAttribute('aria-disabled', String(mode === 'disabled'));
  }

  focus(): void { if (!this.input.disabled) this.input.focus(); }
}

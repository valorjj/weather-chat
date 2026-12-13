import { byId, isTouchPrimary } from './dom';
import { notePixels } from '../game/notePixels';
import { pixelIcon } from './notePaint';
import { showToast } from './toast';
import { reportShortcutLabel } from './shortcuts';
import { hasWeatherWord } from '../game/chatWeather';
import { reportCooldownLeft } from './reportModal';
import { formatCountdown } from '../game/time';

export const CHAT_MAX = 40;
export const HINT_SHOW_MS = 8000;

/** 캔버스 아래 채팅 입력줄(채팅 전용) + 광장 위에 겹친 날씨 제보·꾸미기 픽셀 버튼 (ADR-061) */
export class ChatBar {
  private form = byId<HTMLFormElement>('chat-bar');
  private input = byId<HTMLInputElement>('chat-input');
  private reportBtn = byId<HTMLButtonElement>('report-btn');

  private lookBtn = byId<HTMLButtonElement>('look-btn');
  private noteBtn = byId<HTMLButtonElement>('note-btn'); // 쪽지 남기기 (ADR-168). 초대 방에서는 CSS 가 숨긴다

  private hintBtn = byId<HTMLButtonElement>('chat-report-hint');
  private hintTimer: number | undefined;
  private hintTick: number | undefined;

  constructor(
    onSend: (text: string) => void, onReport: () => void, onLook: () => void = () => undefined,
    onReportText: (text: string) => void = () => undefined,
    onNote: () => void = () => undefined,
  ) {
    this.noteBtn.prepend(pixelIcon(notePixels(false), 2));
    this.noteBtn.addEventListener('click', () => { this.noteBtn.blur(); onNote(); });
    this.input.maxLength = CHAT_MAX;
    this.setMode('disabled');
    this.form.addEventListener('submit', (ev) => {
      ev.preventDefault();
      const t = this.input.value.trim();
      if (!t) return;
      onSend(t);
      this.offerReport(t, onReportText);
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

  /** 날씨 말이 든 채팅을 보낸 본인에게만 '제보로 올릴까요?'를 잠깐 띄운다 (ADR-097). 쿨다운 중이면 남은 시간 */
  private offerReport(text: string, onReportText: (text: string) => void): void {
    this.hideHint();
    if (!hasWeatherWord(text)) return;
    const btn = this.hintBtn;
    const render = (): void => {
      const left = reportCooldownLeft();
      btn.textContent = left > 0 ? `제보는 ${formatCountdown(left)} 뒤에 가능해요` : '제보로 올릴까요?';
      btn.setAttribute('aria-disabled', String(left > 0));
    };
    render();
    btn.hidden = false;
    btn.onclick = () => {
      btn.blur();
      if (reportCooldownLeft() > 0) return; // 쿨다운 중에는 누를 수 없다
      this.hideHint();
      onReportText(text);
    };
    this.hintTick = window.setInterval(render, 500);
    this.hintTimer = window.setTimeout(() => this.hideHint(), HINT_SHOW_MS);
  }

  private hideHint(): void {
    window.clearTimeout(this.hintTimer);
    window.clearInterval(this.hintTick);
    this.hintBtn.hidden = true;
  }

  setMode(mode: 'player' | 'spectator' | 'disabled'): void {
    const on = mode === 'player';
    this.input.disabled = !on;
    byId<HTMLButtonElement>('chat-send').disabled = !on;
    this.input.placeholder = on
      ? (isTouchPrimary() ? '채팅 (최대 40자)' : '채팅 (/ 로 열기, Enter로 전송, 최대 40자)')
      : mode === 'spectator' ? '관람 중에는 채팅할 수 없어요' : '입장 후 채팅할 수 있어요';
    this.reportBtn.disabled = mode === 'disabled';
    this.noteBtn.disabled = !on;
    this.lookBtn.setAttribute('aria-disabled', String(mode === 'disabled'));
  }

  focus(): void { if (!this.input.disabled) this.input.focus(); }
}

import { byId, el } from './dom';
import {
  appendLine, formatBadge, formatHHMM, isNearBottom, nextUnread, onNewLine, type LogLine,
} from './chatLogModel';

const MOBILE_QUERY = '(max-width: 600px)';

/**
 * 채팅 기록 창 (ADR-051). 모든 글은 textContent로만 넣는다(XSS 방지).
 * 데스크톱: 광장 왼쪽 아래 반투명 로그(평소 흐리게, 입력창 포커스·마우스 올림 시 진하게).
 * 휴대폰(≤600px): 접힌 상태는 최근 3줄 + 새 메시지 수 배지, 탭하면 아래에서 올라오는 기록 창(닫기·Esc).
 */
export class ChatLog {
  private root = byId('chatlog');
  private list = byId<HTMLUListElement>('chatlog-list');
  private newBtn = byId<HTMLButtonElement>('chatlog-new');
  private badge = byId('chatlog-badge');
  private closeBtn = byId<HTMLButtonElement>('chatlog-close');
  private lines: LogLine[] = [];
  private myId = '';
  private unread = 0;
  private open = false;
  private mql = typeof window.matchMedia === 'function' ? window.matchMedia(MOBILE_QUERY) : null;

  constructor(private onNickClick: (sessionId: string) => void) {
    this.list.addEventListener('scroll', () => { if (this.nearBottom()) this.newBtn.hidden = true; });
    this.newBtn.addEventListener('click', () => this.scrollToBottom());
    this.closeBtn.addEventListener('click', () => this.setOpen(false));
    // 접힌 휴대폰 상태에서는 어디를 눌러도 펼친다(닉네임 버튼 포함)
    this.root.addEventListener('click', (ev) => {
      if (this.isMobile() && !this.open) { ev.stopPropagation(); ev.preventDefault(); this.setOpen(true); }
    }, true);
    this.root.addEventListener('mouseenter', () => this.root.classList.add('hover'));
    this.root.addEventListener('mouseleave', () => this.root.classList.remove('hover'));
    const input = document.getElementById('chat-input');
    input?.addEventListener('focus', () => this.root.classList.add('typing'));
    input?.addEventListener('blur', () => this.root.classList.remove('typing'));
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && this.open) { ev.preventDefault(); this.setOpen(false); }
    });
    this.mql?.addEventListener?.('change', () => { if (!this.isMobile()) this.setOpen(false); this.scrollToBottom(); });
  }

  setMyId(id: string): void { this.myId = id; }

  show(visible: boolean): void {
    this.root.hidden = !visible;
    if (visible) this.scrollToBottom(); // 숨겨진 동안은 높이가 0이라 맨 아래로 내려가지 못했다
  }

  /** 입장(재입장) 스냅샷으로 통째로 다시 채운다 */
  reset(lines: readonly LogLine[]): void {
    this.lines = [];
    this.list.replaceChildren();
    this.unread = 0;
    this.renderBadge();
    this.newBtn.hidden = true;
    lines.forEach((l) => { this.lines.push(l); this.list.append(this.renderLine(l)); });
    this.scrollToBottom();
  }

  add(line: LogLine): void {
    const mine = line.kind === 'chat' && line.sessionId === this.myId;
    const wasNear = this.nearBottom();
    const { lines, dropped } = appendLine(this.lines, line);
    this.lines = lines;
    for (let i = 0; i < dropped; i++) this.list.firstElementChild?.remove();
    this.list.append(this.renderLine(line));
    if (onNewLine(wasNear, mine) === 'stick') {
      this.scrollToBottom();
    } else {
      this.newBtn.hidden = false;
    }
    this.unread = nextUnread(this.unread, this.open || !this.isMobile(), mine);
    this.renderBadge();
  }

  private isMobile(): boolean { return !!this.mql?.matches; }

  private setOpen(open: boolean): void {
    if (open && !this.isMobile()) return;
    this.open = open;
    this.root.classList.toggle('open', open);
    document.documentElement.classList.toggle('chatlog-open', open);
    if (open) { this.unread = 0; this.renderBadge(); }
    this.scrollToBottom();
  }

  private nearBottom(): boolean { return isNearBottom(this.list); }

  private scrollToBottom(): void {
    this.list.scrollTop = this.list.scrollHeight;
    this.newBtn.hidden = true;
  }

  private renderBadge(): void {
    this.badge.hidden = this.unread === 0;
    this.badge.textContent = this.unread ? `새 메시지 ${formatBadge(this.unread)}` : '';
  }

  private renderLine(l: LogLine): HTMLElement {
    const time = el('span', { class: 'cl-time', text: formatHHMM(l.ts) });
    if (l.kind === 'notice') {
      return el('li', { class: 'cl-line notice' }, [time, el('span', { class: 'cl-text', text: l.text })]);
    }
    const mine = l.sessionId === this.myId;
    const nick = el('button', {
      class: `cl-nick${mine ? ' me' : ''}`, text: l.nickname ?? '', attrs: { type: 'button', tabindex: '-1' },
    });
    const sid = l.sessionId;
    if (sid) nick.addEventListener('click', () => this.onNickClick(sid));
    return el('li', { class: `cl-line${mine ? ' mine' : ''}` }, [time, nick, el('span', { class: 'cl-text', text: l.text })]);
  }
}

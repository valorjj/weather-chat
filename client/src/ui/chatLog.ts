import { byId, el } from './dom';
import {
  appendLine, clampLogSize, dragLogSize, formatBadge, formatHHMM, isNearBottom, keyLogSize, LOG_DEFAULT_SIZE,
  LOG_SIZE_KEY, logMaxSize, nextUnread, onNewLine, parseStoredSize, type LogLine, type LogSize,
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
  private grip = el('button', {
    class: '', attrs: {
      id: 'chatlog-grip', type: 'button', 'aria-label': '채팅 기록 창 크기 조절 (방향키로 8px씩, 더블클릭하면 기본 크기)',
      title: '끌어서 크기 조절 · 더블클릭: 기본 크기',
    },
  });
  /** 원하는 크기(맵이 작아지면 표시만 줄이고, 다시 커지면 원래대로 돌아온다) */
  private size: LogSize = this.loadSize();
  private mql = typeof window.matchMedia === 'function' ? window.matchMedia(MOBILE_QUERY) : null;

  constructor(private onNickClick: (sessionId: string) => void) {
    this.root.append(this.grip);
    this.setupResize();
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

  // ---- PC 크기 조절 (ADR-107) ----
  private loadSize(): LogSize {
    try { return parseStoredSize(localStorage.getItem(LOG_SIZE_KEY)) ?? { ...LOG_DEFAULT_SIZE }; } catch { return { ...LOG_DEFAULT_SIZE }; }
  }

  private saveSize(): void {
    try { localStorage.setItem(LOG_SIZE_KEY, JSON.stringify(this.size)); } catch { /* 저장 불가(사생활 보호 모드 등)면 이번만 */ }
  }

  private maxSize(): LogSize | null {
    const stage = this.root.parentElement;
    if (!stage || stage.clientWidth <= 0 || stage.clientHeight <= 0) return null;
    return logMaxSize(stage.clientWidth, stage.clientHeight);
  }

  /** 표시용 크기를 CSS 변수로 반영. 바닥에 붙어 있었으면 바뀐 뒤에도 바닥에 붙인다 */
  private applySize(): void {
    const max = this.maxSize();
    if (!max) return;
    const s = clampLogSize(this.size, max);
    const wasNear = this.nearBottom();
    this.root.style.setProperty('--cl-w', `${s.w}px`);
    this.root.style.setProperty('--cl-h', `${s.h}px`);
    if (wasNear) this.scrollToBottom();
  }

  private setupResize(): void {
    const g = this.grip;
    let start: { x: number; y: number; size: LogSize; max: LogSize; id: number } | null = null;
    const stop = (ev: Event): void => { ev.stopPropagation(); };
    for (const t of ['mousedown', 'mouseup', 'click', 'touchstart', 'touchend', 'pointerup']) g.addEventListener(t, stop);
    g.addEventListener('pointerdown', (ev) => {
      if (this.isMobile() || ev.button !== 0) return;
      const max = this.maxSize();
      if (!max) return;
      ev.preventDefault(); // 텍스트 선택·포커스 이동 방지
      ev.stopPropagation(); // 게임 캔버스(클릭 이동)로 안 가게
      g.focus({ preventScroll: true });
      start = { x: ev.clientX, y: ev.clientY, size: clampLogSize(this.size, max), max, id: ev.pointerId };
      try { g.setPointerCapture(ev.pointerId); } catch { /* 이미 끝난 포인터 */ }
      this.root.classList.add('resizing');
    });
    g.addEventListener('pointermove', (ev) => {
      if (!start || ev.pointerId !== start.id) return;
      ev.stopPropagation();
      this.size = dragLogSize(start.size, ev.clientX - start.x, ev.clientY - start.y, start.max);
      this.applySize();
    });
    const end = (ev: PointerEvent): void => {
      if (!start || ev.pointerId !== start.id) return;
      ev.stopPropagation();
      start = null;
      this.root.classList.remove('resizing');
      try { g.releasePointerCapture(ev.pointerId); } catch { /* 이미 풀림 */ }
      this.saveSize();
    };
    g.addEventListener('pointerup', end);
    g.addEventListener('pointercancel', end);
    g.addEventListener('lostpointercapture', () => {
      if (start) { start = null; this.root.classList.remove('resizing'); this.saveSize(); }
    });
    g.addEventListener('dblclick', (ev) => {
      ev.stopPropagation();
      this.size = { ...LOG_DEFAULT_SIZE };
      this.applySize();
      this.saveSize();
    });
    g.addEventListener('keydown', (ev) => {
      const max = this.maxSize();
      if (!max) return;
      const next = keyLogSize(clampLogSize(this.size, max), ev.key, max);
      if (!next) return;
      ev.preventDefault();
      ev.stopPropagation();
      this.size = next;
      this.applySize();
      this.saveSize();
    });
    // 맵(#stage)이 정수 배율 재배치로 작아지거나 커지면 범위 안으로 다시 맞춘다 (ADR-099)
    const stage = this.root.parentElement;
    if (stage && typeof ResizeObserver === 'function') new ResizeObserver(() => this.applySize()).observe(stage);
    else window.addEventListener('resize', () => this.applySize());
    this.applySize();
  }

  setMyId(id: string): void { this.myId = id; }

  show(visible: boolean): void {
    this.root.hidden = !visible;
    if (visible) { this.applySize(); this.scrollToBottom(); } // 숨겨진 동안은 높이가 0이라 맨 아래로 내려가지 못했다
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

import type { NoteInfo } from '../protocol';
import { NOTE_MAX, draftState, timeAgo } from '../game/notes';
import { heartPixels, notePixels, stampPixels } from '../game/notePixels';
import { byId, el, isModalOpen, modalClosed, modalOpened } from './dom';
import { pixelIcon } from './notePaint';
import './noteView.css';

/**
 * 쪽지 쓰기 창과 펼친 쪽지 창 (ADR-165 A, ADR-168). 쪽지 본문은 늘 textContent 로만 넣는다(XSS 방지).
 * 서버 요청·상태 규칙은 PlazaScene 과 game/notes.ts 가 맡고, 여기는 그리기와 입력만 한다.
 */

// ---------------------------------------------------------------- 쓰기 창
let composerOpen = false;

export interface Composer {
  /** 전송 중: 버튼을 잠근다 */
  setBusy(busy: boolean): void;
  setError(text: string): void;
  close(): void;
}

/** 쪽지 쓰기 창. Esc·바깥 클릭으로 닫힌다. 이미 열려 있으면 null */
export function openComposer(onSubmit: (text: string) => void): Composer | null {
  if (composerOpen) return null;
  composerOpen = true;
  modalOpened();

  const input = el('input', { class: 'field note-input', attrs: { type: 'text', maxlength: String(NOTE_MAX * 2), placeholder: '지나가는 사람에게 한마디', autocomplete: 'off', 'aria-label': '쪽지 내용' } });
  const count = el('span', { class: 'counter', text: `0/${NOTE_MAX}` });
  const error = el('p', { class: 'form-error', attrs: { role: 'alert' } });
  const submit = el('button', { class: 'px-btn px-yellow', text: '놓기', attrs: { type: 'submit' } });
  const cancel = el('button', { class: 'px-btn', text: '닫기', attrs: { type: 'button' } });
  const head = el('h2', {}, [pixelIcon(notePixels(false), 1), '쪽지 남기기']);
  const form = el('form', { class: 'modal m-note' }, [
    head,
    el('p', { class: 'muted', text: '지금 서 있는 자리에 놓아요. 이름은 보이지 않고, 24시간 뒤에 사라져요. 하루 3장까지 쓸 수 있어요.' }),
    el('label', {}, [el('span', { text: '내용 ' }), count, input]),
    error,
    el('div', { class: 'row end' }, [cancel, submit]),
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [form]);
  byId('modal-root').append(backdrop);

  const close = (): void => {
    window.removeEventListener('keydown', onKey, true);
    backdrop.remove();
    composerOpen = false;
    modalClosed();
  };
  const onKey = (ev: KeyboardEvent): void => { if (ev.key === 'Escape') close(); };
  window.addEventListener('keydown', onKey, true);
  cancel.addEventListener('click', close);
  backdrop.addEventListener('mousedown', (ev) => { if (ev.target === backdrop) close(); });
  input.addEventListener('input', () => {
    const n = Array.from(input.value).length; // 입력 도중에는 공백 정리 전 글자 수로 센다
    count.textContent = `${n}/${NOTE_MAX}`;
    count.classList.toggle('over', n > NOTE_MAX);
    error.textContent = '';
  });
  form.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const d = draftState(input.value);
    if (d.count === 0) { error.textContent = '내용을 써 주세요.'; return; }
    if (!d.ok) { error.textContent = `${NOTE_MAX}자까지 쓸 수 있어요. (${d.count}자)`; return; }
    error.textContent = '';
    onSubmit(d.text);
  });
  input.focus();

  return {
    setBusy(busy) { submit.disabled = busy; submit.textContent = busy ? '놓는 중…' : '놓기'; },
    setError(text) { error.textContent = text; submit.disabled = false; submit.textContent = '놓기'; input.focus(); },
    close,
  };
}

// ---------------------------------------------------------------- 펼친 쪽지
export interface CardHooks {
  onLike(id: number): void;
  onReport(id: number): void;
  /** Esc·바깥 클릭·닫기 버튼 */
  onDismiss(): void;
}

/** 맵(20줄) 아래쪽 절반에 놓인 쪽지는 창을 위쪽에 띄운다 */
const NOTE_CARD_TOP_FROM_ROW = 10;
const REPORT_ARM_MS = 3000;
const PENDING_MS = 3000;

/** 맵 위에 뜨는 펼친 쪽지 창(비모달: 걸어 다닐 수 있다). 공감해요 도장 버튼 하나, 신고(두 번 눌러야 함), 닫기 */
export class NoteCard {
  private root = el('section', { class: 'note-card', attrs: { id: 'note-card', role: 'dialog', 'aria-label': '쪽지' } });
  private paper = el('p', { class: 'nc-text' });
  private meta = el('p', { class: 'nc-meta' });
  private stampLabel = el('span', { class: 'nc-stamp-label' });
  private stamp = el('button', { class: 'px-btn nc-stamp', attrs: { type: 'button' } });
  private heartCount = el('span', { class: 'nc-likes' });
  private report = el('button', { class: 'nc-report', attrs: { type: 'button' } });
  private close = el('button', { class: 'nc-close', text: '✕', attrs: { type: 'button', 'aria-label': '쪽지 닫기', title: '닫기 (Esc)' } });
  private id: number | null = null;
  private pending: number | undefined;
  private armed: number | undefined;
  private reported = new Set<number>();

  constructor(hooks: CardHooks) {
    this.root.hidden = true;
    this.stamp.append(pixelIcon(stampPixels(), 2), this.stampLabel);
    const likes = el('span', { class: 'nc-likes-wrap' }, [pixelIcon(heartPixels(), 2), this.heartCount]);
    this.root.append(
      this.paper, this.meta,
      el('div', { class: 'nc-actions' }, [this.stamp, likes, this.report, this.close]),
    );
    byId('stage').append(this.root);

    this.stamp.addEventListener('click', () => {
      if (this.id === null || this.stamp.disabled) return;
      this.setPending(true);
      hooks.onLike(this.id);
    });
    this.report.addEventListener('click', () => {
      if (this.id === null || this.reported.has(this.id)) return;
      if (this.armed === undefined) { // 첫 번째 누름: 확인을 한 번 더 받는다
        this.armed = window.setTimeout(() => { this.armed = undefined; this.renderReport(); }, REPORT_ARM_MS);
        this.renderReport();
        return;
      }
      window.clearTimeout(this.armed);
      this.armed = undefined;
      hooks.onReport(this.id);
    });
    this.close.addEventListener('click', () => hooks.onDismiss());
    // 바깥 클릭(캔버스 포함)·Esc 로 닫는다. 모달이 열려 있으면 모달이 먼저 닫히도록 건드리지 않는다
    document.addEventListener('pointerdown', (ev) => {
      if (this.id === null || isModalOpen() || (ev.target instanceof Node && this.root.contains(ev.target))) return;
      hooks.onDismiss();
    }, true);
    window.addEventListener('keydown', (ev) => {
      if (this.id === null || isModalOpen() || ev.key !== 'Escape') return;
      hooks.onDismiss();
    }, true);
  }

  get openId(): number | null { return this.id; }

  /** 보여 주기(이미 같은 쪽지면 내용만 새로 고친다) */
  show(n: NoteInfo): void {
    if (this.id !== n.id) this.disarm();
    this.id = n.id;
    this.paper.textContent = n.text;
    this.meta.textContent = `${n.mine ? '내가 남긴 쪽지' : '지나가던 사람의 쪽지'} · ${timeAgo(n.created_at, Date.now())}`;
    this.root.classList.toggle('mine', n.mine);
    this.root.classList.toggle('top', n.y >= NOTE_CARD_TOP_FROM_ROW); // 맵 아래쪽 절반의 쪽지면 창은 위로
    this.heartCount.textContent = String(n.likes);
    this.heartCount.parentElement?.setAttribute('aria-label', `공감 ${n.likes}명`);
    const stamp = this.stamp;
    stamp.classList.toggle('on', n.liked);
    stamp.setAttribute('aria-pressed', String(n.liked));
    stamp.dataset.mine = String(n.mine);
    this.stampLabel.textContent = n.mine ? '내 쪽지' : n.liked ? '공감했어요' : '공감해요';
    stamp.title = n.mine ? '내 쪽지에는 공감할 수 없어요' : n.liked ? '한 번 더 누르면 공감을 취소해요' : '공감해요 도장 찍기';
    this.setPending(false); // 서버가 새 값을 줬으니 대기 해제(내 쪽지면 계속 잠김)
    this.report.hidden = n.mine;
    this.renderReport();
    this.root.hidden = false;
  }

  hide(): void {
    this.id = null;
    this.root.hidden = true;
    this.setPending(false);
    this.disarm();
  }

  /** 신고가 접수됐다(또는 이미 신고한 쪽지) */
  markReported(id: number): void {
    this.reported.add(id);
    this.disarm();
    if (this.id === id) this.renderReport();
  }

  /** 서버가 거절해 대기를 풀어야 할 때 */
  settle(): void { this.setPending(false); this.disarm(); }

  private setPending(on: boolean): void {
    window.clearTimeout(this.pending);
    this.pending = undefined;
    this.stamp.disabled = on || this.stamp.dataset.mine === 'true';
    if (on) this.pending = window.setTimeout(() => { this.pending = undefined; this.stamp.disabled = this.stamp.dataset.mine === 'true'; }, PENDING_MS);
  }

  private disarm(): void {
    window.clearTimeout(this.armed);
    this.armed = undefined;
    this.renderReport();
  }

  private renderReport(): void {
    const done = this.id !== null && this.reported.has(this.id);
    this.report.disabled = done;
    this.report.textContent = done ? '신고했어요' : this.armed !== undefined ? '정말 신고할까요?' : '신고';
    this.report.classList.toggle('armed', this.armed !== undefined);
  }
}

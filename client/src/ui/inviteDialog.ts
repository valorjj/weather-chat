/** 초대 방용 도트 안내·확인 창(T75). 안내는 확인 버튼 하나, 확인은 취소/확인 두 개 (한 번 묻는다) */
import { byId, el, modalClosed, modalOpened } from './dom';
import './inviteModal.css';

export interface InviteDialogOptions {
  title: string;
  lines: string[];
  okLabel: string;
  /** 있으면 확인 창(취소 버튼). Esc 는 취소, 없으면 Esc 가 확인 */
  cancelLabel?: string;
  /** 되돌릴 수 없는 일(내보내기·방 닫기): 기본 포커스를 취소에 둔다 */
  danger?: boolean;
  onOk(): void;
  onCancel?(): void;
}

export interface InviteDialog { close(): void }

export function openInviteDialog(o: InviteDialogOptions): InviteDialog {
  const ok = el('button', { class: `px-btn ${o.danger ? 'px-red' : 'px-blue'}`, text: o.okLabel, attrs: { type: 'button' } });
  const cancel = o.cancelLabel ? el('button', { class: 'px-btn', text: o.cancelLabel, attrs: { type: 'button' } }) : null;
  const dialog = el('div', { class: 'modal m-invite-note', attrs: { role: o.cancelLabel ? 'alertdialog' : 'dialog', 'aria-modal': 'true', 'aria-label': o.title } }, [
    el('h2', { text: o.title }),
    el('div', { class: 'invite-lines' }, o.lines.map((t) => el('p', { text: t }))),
    el('div', { class: 'invite-actions' }, [...(cancel ? [cancel] : []), ok]),
  ]);
  const backdrop = el('div', { class: 'backdrop invite-backdrop' }, [dialog]);
  let done = false;
  const finish = (cb?: () => void): void => {
    if (done) return;
    done = true;
    document.removeEventListener('keydown', onKey, true);
    backdrop.remove();
    modalClosed();
    cb?.();
  };
  function onKey(ev: KeyboardEvent): void {
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); finish(cancel ? o.onCancel : o.onOk); return; }
    if (ev.key === 'Tab') { // 창 밖으로 나가지 않게 두 버튼 사이만 돈다
      const order = cancel ? [cancel, ok] : [ok];
      const i = order.indexOf(document.activeElement as HTMLButtonElement);
      ev.preventDefault();
      order[(i + (ev.shiftKey ? -1 : 1) + order.length) % order.length].focus();
    }
  }
  ok.addEventListener('click', () => finish(o.onOk));
  cancel?.addEventListener('click', () => finish(o.onCancel));
  document.addEventListener('keydown', onKey, true);
  byId('modal-root').append(backdrop);
  modalOpened();
  (o.danger && cancel ? cancel : ok).focus();
  return { close: () => finish() };
}

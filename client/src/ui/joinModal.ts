import { NICK_MAX, nicknameError } from '../net/nickname';
import { byId, el, modalClosed, modalOpened } from './dom';

export interface JoinModal {
  setError(message: string): void;
  setBusy(busy: boolean, label?: string): void;
  close(): void;
}

export { NICK_MAX };

/** 입장 모달. 닉네임 제출 시 onSubmit(trimmed) */
export function showJoinModal(onSubmit: (nickname: string) => void, prefill = ''): JoinModal {
  const root = byId('modal-root');
  const input = el('input', {
    class: 'field',
    attrs: { type: 'text', maxlength: String(NICK_MAX), placeholder: '닉네임 (1~10자, # 불가)', autocomplete: 'off', 'aria-label': '닉네임' },
  });
  const error = el('p', { class: 'form-error', attrs: { role: 'alert' } });
  const button = el('button', { class: 'btn primary', text: '입장하기', attrs: { type: 'submit' } });
  const form = el('form', { class: 'modal' }, [
    el('h2', { text: '강남 체감날씨 광장' }),
    el('p', { class: 'muted', text: '로그인 없이 닉네임만으로 입장해요. 닉네임 뒤에 #태그가 자동으로 붙어요.' }),
    input, error, button,
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [form]);
  input.value = Array.from(prefill).slice(0, NICK_MAX).join('');
  root.append(backdrop);
  modalOpened();
  input.focus();
  input.select();

  form.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const nick = input.value.trim();
    const problem = nicknameError(nick);
    if (problem) {
      error.textContent = problem;
      return;
    }
    error.textContent = '';
    onSubmit(nick);
  });

  return {
    setError(message) { error.textContent = message; input.focus(); },
    setBusy(busy, label) {
      button.disabled = busy;
      input.disabled = busy;
      button.textContent = busy ? (label ?? '연결 중…') : '입장하기';
    },
    close() { backdrop.remove(); modalClosed(); },
  };
}

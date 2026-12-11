import { CHARACTER_KINDS, characterUrl, type CharacterKind } from '../assets/manifest';
import { loadCharacterKind, saveCharacterKind } from '../net/characterKind';
import { NICK_MAX, nicknameError } from '../net/nickname';
import { byId, el, modalClosed, modalOpened } from './dom';
import { porchIntro, porchStatus } from './frontPorchModel';
import { modalIcon } from './modalIcons';
import type { BoardResponse } from '../protocol';

export interface JoinModal {
  /** 현관 현황 줄(지금 N명·분위기). 데이터가 없거나 알 수 없으면 줄을 숨긴다 (ADR-070) */
  setPorch(board: Pick<BoardResponse, 'player_count' | 'dominant_mood'> | null | undefined): void;
  setError(message: string): void;
  setBusy(busy: boolean, label?: string): void;
  close(): void;
}

export { NICK_MAX };

const KIND_LABEL: Record<CharacterKind, string> = { m: '남자 캐릭터', f: '여자 캐릭터' };

/** 캐릭터 선택 버튼 두 개(라디오 그룹): 각 시트의 정면 대기 프레임(16x32)을 4배로 보여 준다 (ADR-041) */
function characterPicker(initial: CharacterKind): { root: HTMLElement; value: () => CharacterKind } {
  let current = initial;
  const buttons = new Map<CharacterKind, HTMLButtonElement>();
  const sync = () => {
    for (const [k, b] of buttons) {
      b.setAttribute('aria-checked', String(k === current));
      b.tabIndex = k === current ? 0 : -1;
    }
  };
  for (const k of CHARACTER_KINDS) {
    const sprite = el('span', { class: 'char-sprite', attrs: { 'aria-hidden': 'true' } });
    sprite.style.backgroundImage = `url(${characterUrl(k, 0)})`;
    const b = el('button', { class: 'char-choice', attrs: { type: 'button', role: 'radio', 'aria-label': KIND_LABEL[k], 'data-kind': k } }, [sprite]);
    b.addEventListener('click', () => { current = k; sync(); });
    b.addEventListener('keydown', (ev) => {
      if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
      ev.preventDefault();
      current = CHARACTER_KINDS[(CHARACTER_KINDS.indexOf(k) + 1) % CHARACTER_KINDS.length];
      sync();
      buttons.get(current)?.focus();
    });
    buttons.set(k, b);
  }
  sync();
  const root = el('div', { class: 'char-picker', attrs: { role: 'radiogroup', 'aria-label': '캐릭터 선택' } }, [...buttons.values()]);
  return { root, value: () => current };
}

/** 입장 모달. 닉네임·캐릭터 종류 제출 시 onSubmit(trimmed, kind). 고른 종류는 기억해 다음 입장 때 기본값으로 쓴다. */
export interface JoinPlaceContext {
  /** 고른 장소 이름(예: '역삼역', '수원시') */
  title: string;
  /** 현관 소개에 쓰는 지역 이름(강남구·수원시) */
  regionLabel: string;
  /** '바꾸기' → 1단계(장소 고르기)로 돌아간다 */
  onChange?: () => void;
  /** 초대 방(T75): 있으면 현관 소개 대신 이 안내 줄들을 보인다 */
  notes?: string[];
}

export function showJoinModal(onSubmit: (nickname: string, character: CharacterKind) => void, prefill = '', place?: JoinPlaceContext): JoinModal {
  const root = byId('modal-root');
  const input = el('input', {
    class: 'field',
    attrs: { type: 'text', maxlength: String(NICK_MAX), placeholder: '닉네임 (1~10자, # 불가)', autocomplete: 'off', 'aria-label': '닉네임' },
  });
  const picker = characterPicker(loadCharacterKind());
  const error = el('p', { class: 'form-error', attrs: { role: 'alert' } });
  const button = el('button', { class: 'px-btn px-blue', text: '입장하기', attrs: { type: 'submit' } });
  const status = el('p', { class: 'porch-status', attrs: { 'aria-live': 'polite' } });
  status.hidden = true;
  const logo = el('img', { class: 'porch-logo', attrs: { src: '/favicon-32.png', alt: '', width: '56', height: '56', 'aria-hidden': 'true' } });
  const porch = el('div', { class: 'porch' }, [
    logo,
    el('div', { class: 'porch-text' }, [el('p', { class: 'porch-intro', text: porchIntro(place?.regionLabel) }), status]),
  ]);
  const changeBtn = el('button', { class: 'px-btn', text: '바꾸기', attrs: { type: 'button', 'aria-label': '장소 바꾸기' } });
  changeBtn.addEventListener('click', () => place?.onChange?.());
  const placeRow = place
    ? el('div', { class: 'porch-place' }, [el('b', { text: place.title, attrs: { 'data-role': 'place-title' } }), ...(place.onChange ? [changeBtn] : [])])
    : null;
  const form = el('form', { class: 'modal m-join' }, [
    el('h2', {}, [modalIcon('join'), '체감날씨']),
    ...(placeRow ? [placeRow] : []),
    place?.notes ? el('ul', { class: 'ic-notes', attrs: { 'data-role': 'invite-notes' } }, place.notes.map((t) => el('li', { text: t }))) : porch,
    el('p', { class: 'muted', text: '로그인 없이 닉네임만으로 입장해요. 닉네임 뒤에 #태그가 자동으로 붙어요.' }),
    input,
    el('p', { class: 'muted', text: '캐릭터를 골라 주세요 (입장 후에는 바꿀 수 없어요)' }),
    picker.root,
    error, button,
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
    const kind = picker.value();
    saveCharacterKind(kind);
    onSubmit(nick, kind);
  });

  return {
    setPorch(board) {
      const text = porchStatus(board);
      status.textContent = text ?? '';
      status.hidden = text === null;
    },
    setError(message) { error.textContent = message; input.focus(); },
    setBusy(busy, label) {
      button.disabled = busy;
      changeBtn.disabled = busy;
      input.disabled = busy;
      button.textContent = busy ? (label ?? '연결 중…') : '입장하기';
    },
    close() { backdrop.remove(); modalClosed(); },
  };
}

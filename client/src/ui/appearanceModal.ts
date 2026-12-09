import { CHARACTER_KINDS, CHARACTER_VARIANTS, characterUrl, type CharacterKind } from '../assets/manifest';
import { byId, el, modalClosed, modalOpened } from './dom';
import { modalIcon } from './modalIcons';

const KIND_NAME: Record<CharacterKind, string> = { m: '남자', f: '여자' };

export interface AppearanceModal {
  close(): void;
}

let current: AppearanceModal | null = null;

export function isAppearanceModalOpen(): boolean {
  return current !== null;
}

/**
 * 꾸미기 창(ADR-047): 성별 2 × 옷 색 8 = 16종을 실제 캐릭터 시트의 정면 대기 프레임으로 보여 주고,
 * 하나를 고르면 onPick(kind, color)을 부르고 닫는다. Esc·바깥 클릭·닫기 버튼으로도 닫는다.
 */
export function openAppearanceModal(
  selected: { kind: CharacterKind; color: number },
  onPick: (kind: CharacterKind, color: number) => void,
): AppearanceModal {
  current?.close();
  const root = byId('modal-root');
  const choices: HTMLButtonElement[] = [];
  for (const kind of CHARACTER_KINDS) {
    for (let color = 0; color < CHARACTER_VARIANTS; color++) {
      const sprite = el('span', { class: 'char-sprite', attrs: { 'aria-hidden': 'true' } });
      sprite.style.backgroundImage = `url(${characterUrl(kind, color)})`;
      const on = kind === selected.kind && color === selected.color;
      const b = el('button', {
        class: 'char-choice small',
        attrs: {
          type: 'button', role: 'radio', 'aria-checked': String(on),
          'aria-label': `${KIND_NAME[kind]} ${color + 1}번 색`, 'data-kind': kind, 'data-color': String(color),
        },
      }, [sprite]);
      b.addEventListener('click', () => { modal.close(); onPick(kind, color); });
      choices.push(b);
    }
  }
  const grid = el('div', { class: 'look-grid', attrs: { role: 'radiogroup', 'aria-label': '외형 선택' } }, choices);
  const closeBtn = el('button', { class: 'px-btn', text: '닫기', attrs: { type: 'button' } });
  const dialog = el('div', { class: 'modal wide m-look', attrs: { role: 'dialog', 'aria-label': '꾸미기' } }, [
    el('h2', {}, [modalIcon('look'), '꾸미기']),
    el('p', { class: 'muted', text: '남자·여자 8가지 색 중에서 골라 주세요. 모두에게 바로 보여요.' }),
    grid,
    el('div', { class: 'modal-actions' }, [closeBtn]),
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [dialog]);
  const onKey = (ev: KeyboardEvent) => {
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); modal.close(); }
  };
  let closed = false;
  const modal: AppearanceModal = {
    close() {
      if (closed) return;
      closed = true;
      window.removeEventListener('keydown', onKey, true);
      backdrop.remove();
      modalClosed();
      if (current === modal) current = null;
    },
  };
  closeBtn.addEventListener('click', () => modal.close());
  backdrop.addEventListener('pointerdown', (ev) => { if (ev.target === backdrop) modal.close(); });
  window.addEventListener('keydown', onKey, true);
  root.append(backdrop);
  modalOpened();
  current = modal;
  choices.find((b) => b.getAttribute('aria-checked') === 'true')?.focus();
  return modal;
}

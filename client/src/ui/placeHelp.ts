/** 장소 안내 도트 창(T71, ADR-150): 장소 고르기 창 위에 겹쳐 뜬다. 닫기 = ✕·Esc·바깥 클릭 */
import { byId, el, modalClosed, modalOpened } from './dom';
import { helpIconCanvas } from './placeHelpIcons';
import { PLACE_HELP_ROWS, PLACE_HELP_TITLE, createHelpController, type HelpController } from './placeHelpModel';

/** opener = (?) 버튼(닫으면 포커스가 돌아온다), under = 뒤에 깔리는 장소 고르기 창(열려 있는 동안 inert) */
export function createPlaceHelp(opener: HTMLElement, under: HTMLElement): HelpController {
  const closeBtn = el('button', { class: 'place-x', text: '✕', attrs: { type: 'button', 'aria-label': '안내 닫기', title: '닫기 (Esc)' } });
  const rows = PLACE_HELP_ROWS.map((r) => el('li', { class: 'help-row' }, [
    el('span', { class: 'help-ico', attrs: { 'aria-hidden': 'true' } }, [helpIconCanvas(r.icon, 3)]),
    el('p', { class: 'help-text' }, [el('b', { text: r.title }), el('span', { text: r.text })]),
  ]));
  const dialog = el('div', { class: 'modal m-help', attrs: { role: 'dialog', 'aria-modal': 'true', 'aria-label': PLACE_HELP_TITLE, tabindex: '-1' } }, [
    el('h2', {}, [el('span', { class: 'modal-ico', attrs: { 'aria-hidden': 'true' } }, [helpIconCanvas('help', 2)]), PLACE_HELP_TITLE]),
    closeBtn,
    el('ul', { class: 'help-list' }, rows),
  ]);
  const backdrop = el('div', { class: 'backdrop help-backdrop' }, [dialog]);

  const ctl = createHelpController({
    show() { under.inert = true; byId('modal-root').append(backdrop); modalOpened(); },
    hide() { backdrop.remove(); under.inert = false; modalClosed(); },
    focusInside() { (document.activeElement === dialog ? closeBtn : dialog).focus(); },
    focusOpener() { opener.focus(); },
  });
  closeBtn.addEventListener('click', () => ctl.close());
  backdrop.addEventListener('click', (ev) => { if (ev.target === backdrop) ctl.close(); });
  return ctl;
}

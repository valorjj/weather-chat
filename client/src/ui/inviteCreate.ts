/** '초대 방 만들기' 도트 창(T75): 어디 있는 사무실인가요? → 유효시간 → 링크 복사. 장소 고르기 창 위에 겹쳐 뜬다 */
import { postInvite, ApiError, type InviteCreated } from '../net/api';
import { regionOf, type PlaceInfo, type PlacesTable } from '../net/places';
import { byId, el, modalClosed, modalOpened } from './dom';
import { INVITE_CAPACITY, INVITE_HOURS, INVITE_NOTES, createErrorText, hoursLabel, inviteLink, saveHostKey, type InviteHours } from './inviteModel';
import { modalIcon } from './modalIcons';
import './inviteModal.css';
import { officeGroups, placesForTab, type PlaceTab } from './placeSearch';
import { AREA_PALETTE, areaKeyOf } from './regionPalette';

/** 만들 수 있는 지역: 오피스 지구·서울 구·경기 시(역은 불가) */
export const INVITE_TABS: PlaceTab[] = ['office', 'seoul', 'gyeonggi'];
const TAB_TEXT: Record<string, string> = { office: '오피스 지구', seoul: '서울 구', gyeonggi: '경기 시' };

export interface InviteCreateOptions {
  table: PlacesTable;
  /** 지금 있는 장소(오피스·구·시이면 미리 골라 둔다) */
  currentPlaceId?: string | null;
  /** 결과 화면 '이 방으로 들어가기' */
  onEnter(token: string): void;
  /** 창이 닫힐 때(들어가기로 닫힌 경우 포함) */
  onClosed?(): void;
}

export interface InviteCreate { isOpen(): boolean; close(): void }

export function openInviteCreate(opts: InviteCreateOptions, under: HTMLElement): InviteCreate {
  const { table } = opts;
  const pre = table.places.find((p) => p.id === opts.currentPlaceId && (p.kind === 'office' || p.kind === 'gu' || p.kind === 'city')) ?? null;
  let tab: PlaceTab = pre ? (pre.kind === 'office' ? 'office' : pre.kind === 'city' ? 'gyeonggi' : 'seoul') : 'office';
  let chosen: PlaceInfo | null = pre;
  let hours: InviteHours = 3;
  let busy = false;
  let open = true;

  const closeBtn = el('button', { class: 'place-x', text: '✕', attrs: { type: 'button', 'aria-label': '닫기', title: '닫기 (Esc)' } });
  const body = el('div', { class: 'ic-body' });
  const dialog = el('div', { class: 'modal m-invite', attrs: { role: 'dialog', 'aria-modal': 'true', 'aria-label': '초대 방 만들기', tabindex: '-1' } }, [
    el('h2', { attrs: { 'data-role': 'ic-title' } }),
    closeBtn,
    body,
  ]);
  const backdrop = el('div', { class: 'backdrop help-backdrop' }, [dialog]);
  const setTitle = (t: string): void => { dialog.querySelector('h2')?.replaceChildren(modalIcon('join'), t); };

  function colorize(b: HTMLElement, p: PlaceInfo): void {
    const a = AREA_PALETTE[areaKeyOf(regionOf(table, p))];
    b.style.setProperty('--pc-bg', a.bg);
    b.style.setProperty('--pc-fg', a.fg);
  }

  // ---- 1) 고르기
  function renderForm(error = ''): void {
    setTitle('초대 방 만들기');
    const tabsEl = el('div', { class: 'place-tabs ic-tabs', attrs: { role: 'tablist', 'aria-label': '지역 종류' } }, INVITE_TABS.map((t) => {
      const b = el('button', { class: 'place-tab', text: TAB_TEXT[t], attrs: { type: 'button', role: 'tab', 'aria-selected': String(t === tab), 'data-tab': t } });
      b.addEventListener('click', () => { tab = t; renderForm(); });
      return b;
    }));
    const optBtn = (p: PlaceInfo): HTMLButtonElement => {
      const b = el('button', { class: 'place-btn ic-opt', text: p.label, attrs: { type: 'button', 'aria-pressed': String(chosen?.id === p.id), 'data-place': p.id } });
      colorize(b, p);
      b.addEventListener('click', () => { chosen = p; renderForm(); });
      return b;
    };
    const list = el('div', { class: `place-list ic-list${tab === 'office' ? ' rows' : ''}` },
      tab === 'office'
        ? officeGroups(table).flatMap((g) => [el('p', { class: 'place-sub place-group', text: g.label }), ...g.places.map(optBtn)])
        : placesForTab(table, tab).map(optBtn));
    const pickedBox = el('p', { class: 'ic-picked', attrs: { 'aria-live': 'polite', 'data-role': 'ic-picked' } }, [
      el('span', { class: 'ic-k', text: '고른 곳' }),
      el('b', { text: chosen ? `${chosen.label} 사무실` : '아직 안 골랐어요' }),
    ]);
    const hoursRow = el('div', { class: 'ic-hours', attrs: { role: 'radiogroup', 'aria-label': '유효시간' } }, INVITE_HOURS.map((h) => {
      const b = el('button', { class: 'place-tab', text: hoursLabel(h), attrs: { type: 'button', role: 'radio', 'aria-checked': String(h === hours), 'data-hours': String(h) } });
      b.addEventListener('click', () => { hours = h; renderForm(); });
      return b;
    }));
    const err = el('p', { class: 'form-error', text: error, attrs: { role: 'alert' } });
    const go = el('button', { class: 'px-btn px-blue ic-go', text: busy ? '만드는 중…' : '링크 만들기', attrs: { type: 'submit' } });
    go.disabled = busy || chosen === null;
    const form = el('form', { class: 'ic-form' }, [
      el('p', { class: 'ic-lead', text: '어디 있는 사무실인가요?' }),
      tabsEl, list, pickedBox,
      el('p', { class: 'ic-lead', text: '얼마 동안 열어 둘까요?' }),
      hoursRow,
      el('p', { class: 'muted', text: `링크를 받은 사람만 들어와요 · 최대 ${INVITE_CAPACITY}명 · 모두 같은 정장` }),
      err, go,
    ]);
    form.addEventListener('submit', (ev) => { ev.preventDefault(); void submit(); });
    body.replaceChildren(form);
    list.querySelector<HTMLElement>('[aria-pressed="true"]')?.scrollIntoView?.({ block: 'nearest' });
  }

  async function submit(): Promise<void> {
    if (busy || !chosen) return;
    busy = true;
    renderForm();
    try {
      const made = await postInvite(chosen.id, hours);
      if (!open) return;
      saveHostKey(made.token, made.host_key, Date.parse(made.expires_at) || Date.now() + hours * 3600_000, localStore());
      busy = false;
      renderResult(made);
    } catch (e) {
      busy = false;
      if (!open) return;
      renderForm(e instanceof ApiError ? createErrorText(e.status, e.retryAfterSeconds) : createErrorText(0, null));
    }
  }

  // ---- 2) 링크 복사
  function renderResult(made: InviteCreated): void {
    setTitle('링크가 만들어졌어요');
    const link = inviteLink(location.origin, made.token);
    const input = el('input', { class: 'field ic-link', attrs: { type: 'text', readonly: 'true', value: link, 'aria-label': '초대 링크', 'data-role': 'ic-link' } });
    input.value = link;
    const status = el('p', { class: 'ic-copied', attrs: { 'aria-live': 'polite' } });
    const copy = el('button', { class: 'px-btn px-yellow', text: '링크 복사', attrs: { type: 'button' } });
    copy.addEventListener('click', () => { void copyText(link, input).then((ok) => { status.textContent = ok ? '복사했어요! 믿는 사람에게만 보내세요.' : '복사하지 못했어요. 위 링크를 직접 길게 눌러 복사해 주세요.'; }); });
    const enter = el('button', { class: 'px-btn px-blue', text: '이 방으로 들어가기', attrs: { type: 'button' } });
    enter.addEventListener('click', () => { close(); opts.onEnter(made.token); });
    const done = el('button', { class: 'px-btn', text: '닫기', attrs: { type: 'button' } });
    done.addEventListener('click', () => close());
    body.replaceChildren(
      el('p', { class: 'ic-lead', text: `${made.place.label} 사무실 · ${hoursLabel(Math.round(made.expires_in_seconds / 3600))} 동안 열려요` }),
      input, el('div', { class: 'ic-row' }, [copy]), status,
      el('ul', { class: 'ic-notes' }, INVITE_NOTES.map((t) => el('li', { text: t }))),
      el('p', { class: 'muted', text: '방장 권한(내보내기·방 닫기)은 이 브라우저에만 있어요. 다른 기기로 열면 일반 참가자로 들어가요.' }),
      el('div', { class: 'ic-row end' }, [done, enter]),
    );
    input.select();
    enter.focus();
  }

  function close(): void {
    if (!open) return;
    open = false;
    document.removeEventListener('keydown', onKey, true);
    backdrop.remove();
    under.inert = false;
    modalClosed();
    opts.onClosed?.();
  }
  function onKey(ev: KeyboardEvent): void {
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); close(); }
  }
  closeBtn.addEventListener('click', () => close());
  backdrop.addEventListener('click', (ev) => { if (ev.target === backdrop) close(); });
  document.addEventListener('keydown', onKey, true);

  under.inert = true;
  byId('modal-root').append(backdrop);
  modalOpened();
  renderForm();
  dialog.focus();
  return { isOpen: () => open, close };
}

function localStore(): Storage | undefined {
  try { return globalThis.localStorage; } catch { return undefined; }
}

async function copyText(text: string, input: HTMLInputElement): Promise<boolean> {
  try {
    if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(text); return true; }
  } catch { /* 아래 예전 방식으로 */ }
  try {
    input.focus();
    input.select();
    return document.execCommand('copy');
  } catch { return false; }
}

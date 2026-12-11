/** 1단계 '어디서 만날까요?' 장소 고르기 창 (ADR-085). 검색·탭·지금 사람 있는 곳·이어서 들어가기 */
import { placeTitle, regionOf, type PlaceInfo, type PlacesSummary, type PlacesTable } from '../net/places';
import { byId, el, modalClosed, modalOpened } from './dom';
import { modalIcon } from './modalIcons';
import { openInviteCreate, type InviteCreate } from './inviteCreate';
import { createPlaceHelp } from './placeHelp';
import { helpIconCanvas } from './placeHelpIcons';
import { formatKm, nearestPlace } from './nearestPlace';
import { LIVE_MAX, TABS, TAB_LABEL, livePlaces, officeGroups, placeBadge, placesForTab, searchPlaces, type PlaceTab } from './placeSearch';
import { AREA_PALETTE, areaKeyOf } from './regionPalette';
import { togetherText, topTogether } from './togetherModel';

export interface PlacePickerOptions {
  table: PlacesTable;
  /** 마지막으로 들어간 장소 id (알려진 장소일 때만 '이어서 들어가기'로 보인다) */
  lastPlaceId: string | null;
  /** 광장 안에서 열었으면 지금 있는 장소 — 같은 곳을 고르면 그냥 닫고, 취소(✕·Esc)가 가능하다 */
  currentPlaceId?: string | null;
  cancelable?: boolean;
  onPick(place: PlaceInfo): void;
  /** '초대 방 만들기' 결과 화면에서 '이 방으로 들어가기'(T75, ADR-160) */
  onEnterInvite?(token: string): void;
  onCancel?(): void;
}

export interface PlacePicker {
  /** 지금 사람 있는 곳 줄을 채운다(응답이 늦게 와도 됨). 비면 줄을 숨긴다 */
  setSummary(summary: PlacesSummary | null): void;
  close(): void;
}

export function showPlacePicker(opts: PlacePickerOptions): PlacePicker {
  const { table } = opts;
  const root = byId('modal-root');
  let tab: PlaceTab = 'office';
  let query = '';
  let summary: PlacesSummary | null = null;

  const colorize = (b: HTMLElement, p: PlaceInfo): void => {
    const a = AREA_PALETTE[areaKeyOf(regionOf(table, p))];
    b.style.setProperty('--pc-bg', a.bg);
    b.style.setProperty('--pc-fg', a.fg);
  };
  const pick = (p: PlaceInfo): void => {
    if (p.id === opts.currentPlaceId) { cancel(); return; }
    opts.onPick(p);
  };
  const placeBtn = (p: PlaceInfo, label: string, cls = 'place-btn'): HTMLButtonElement => {
    const b = el('button', { class: cls, text: label, attrs: { type: 'button', 'data-place': p.id } });
    colorize(b, p);
    b.addEventListener('click', () => pick(p));
    return b;
  };

  const resume = table.places.find((p) => p.id === opts.lastPlaceId) ?? null;
  const resumeBtn = resume ? placeBtn(resume, `이어서 들어가기 · ${placeTitle(resume)}`, 'place-btn place-resume') : null;
  if (resumeBtn && resume?.id === opts.currentPlaceId) resumeBtn.hidden = true;

  const togetherBtn = el('button', { class: 'place-btn place-together', attrs: { type: 'button' } });
  togetherBtn.hidden = true;
  const liveTitle = el('p', { class: 'place-sub', text: '지금 사람 있는 곳' });
  const liveRow = el('div', { class: 'place-live', attrs: { 'aria-live': 'polite' } });
  const liveBox = el('div', { class: 'place-livebox' }, [liveTitle, liveRow]);
  liveBox.hidden = true;

  const search = el('input', {
    class: 'field place-search',
    attrs: { type: 'search', placeholder: '동네·역·구·시 이름 (초성도: ㄱㄴ)', autocomplete: 'off', 'aria-label': '장소 검색', enterkeyhint: 'search' },
  });
  const locateBtn = el('button', { class: 'place-locate', text: '내 위치로', attrs: { type: 'button', 'aria-label': '내 위치로 가장 가까운 장소 찾기' } });
  const inviteBtn = el('button', { class: 'place-locate place-invite', text: '초대 방 만들기', attrs: { type: 'button', 'aria-haspopup': 'dialog', 'aria-label': '초대 방 만들기 (익명 수다방)' } });
  const locateMsg = el('p', { class: 'place-locate-msg', attrs: { 'aria-live': 'polite' } });
  locateMsg.hidden = true;
  const tabsEl = el('div', { class: 'place-tabs', attrs: { role: 'tablist', 'aria-label': '장소 종류' } });
  const list = el('div', { class: 'place-list', attrs: { 'aria-live': 'polite' } });
  const cancelBtn = el('button', { class: 'place-x', text: '✕', attrs: { type: 'button', 'aria-label': '닫기', title: '닫기 (Esc)' } });

  const helpBtn = el('button', { class: `place-help${opts.cancelable ? ' with-x' : ''}`, attrs: { type: 'button', 'aria-label': '장소 안내', title: '장소 안내', 'aria-haspopup': 'dialog' } }, [helpIconCanvas('help', 2)]);

  const form = el('div', { class: 'modal m-place', attrs: { role: 'dialog', 'aria-modal': 'true', 'aria-label': '어디서 만날까요?' } }, [
    el('h2', {}, [modalIcon('join'), '어디서 만날까요?']),
    ...(opts.cancelable ? [cancelBtn] : []),
    helpBtn,
    togetherBtn,
    ...(resumeBtn ? [resumeBtn] : []),
    liveBox,
    search,
    el('div', { class: 'place-locaterow' }, [locateBtn, ...(opts.onEnterInvite ? [inviteBtn] : []), locateMsg]),
    tabsEl,
    list,
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [form]);
  const help = createPlaceHelp(helpBtn, form); // ADR-150: 날씨는 구·시 공유, 사람·채팅은 장소별
  helpBtn.addEventListener('click', () => help.open());

  let invite: InviteCreate | null = null;
  inviteBtn.addEventListener('click', () => {
    if (invite?.isOpen()) return;
    invite = openInviteCreate({
      table, currentPlaceId: opts.currentPlaceId,
      onEnter: (token) => { close(); opts.onEnterInvite?.(token); },
      onClosed: () => inviteBtn.focus(),
    }, form);
  });

  function renderLive(): void {
    // 1위는 '같이 가기' 큰 버튼에, 나머지만 작은 줄에 둔다(ADR-131). 지금 있는 곳은 둘 다에서 뺀다
    const top = topTogether(table, summary, opts.currentPlaceId);
    togetherBtn.hidden = !top;
    if (top) {
      togetherBtn.replaceChildren(el('span', { class: 'tg-kicker', text: '같이 가기 ▶' }), el('span', { class: 'tg-text', text: togetherText(top) }));
      togetherBtn.setAttribute('aria-label', `같이 가기: ${togetherText(top)}`);
      togetherBtn.dataset.place = top.place.id;
      togetherBtn.onclick = () => pick(top.place);
    }
    if (resumeBtn && resume) resumeBtn.hidden = resume.id === opts.currentPlaceId || resume.id === top?.place.id; // 같은 곳이면 큰 버튼 하나만
    const live = livePlaces(table, summary, LIVE_MAX + 1).filter((l) => l.place.id !== top?.place.id && l.place.id !== opts.currentPlaceId).slice(0, LIVE_MAX);
    liveBox.hidden = live.length === 0;
    liveRow.replaceChildren(...live.map(({ place, count }) => placeBtn(place, `${placeTitle(place)} ${count}명`, 'place-btn place-chip')));
  }

  function renderTabs(): void {
    tabsEl.hidden = query.trim() !== '';
    tabsEl.replaceChildren(...TABS.map((t) => {
      const b = el('button', { class: 'place-tab', text: TAB_LABEL[t], attrs: { type: 'button', role: 'tab', 'aria-selected': String(t === tab), 'data-tab': t } });
      b.addEventListener('click', () => { tab = t; renderTabs(); renderList(); });
      return b;
    }));
  }

  function renderList(): void {
    const searching = query.trim() !== '';
    const items = searching ? searchPlaces(table, query) : placesForTab(table, tab);
    if (!items.length) {
      list.replaceChildren(el('p', { class: 'place-empty', text: searching ? `'${query.trim()}' 에 맞는 곳이 없어요` : '아직 이 종류의 장소가 없어요' }));
      return;
    }
    const rows = searching || tab === 'station' || tab === 'office';
    list.className = `place-list${rows ? ' rows' : ''}`;
    if (!searching && tab === 'office') {
      list.replaceChildren(...officeGroups(table).flatMap((g) => [
        el('p', { class: 'place-sub place-group', text: g.label }),
        ...g.places.map((p) => placeBtn(p, p.label)),
      ]));
      return;
    }
    list.replaceChildren(...items.map((p) => {
      const b = placeBtn(p, searching || tab === 'station' ? placeTitle(p) : p.label);
      if (searching) b.append(el('span', { class: 'place-badge', text: placeBadge(p) })); // 검색 결과: 오피스 지구·지하철역·서울 구·경기 시 구분
      return b;
    }));
  }

  // 내 위치로(ADR-139): 버튼을 누를 때만 위치를 묻는다. 좌표는 여기서 거리 계산에만 쓰고 저장·전송·로그하지 않는다
  let closed = false;
  let locating = false;
  const say = (text: string): void => { locateMsg.textContent = text; locateMsg.hidden = text === ''; };
  function locate(): void {
    if (locating) return;
    if (!('geolocation' in navigator) || !navigator.geolocation) { say('이 브라우저에서는 위치를 쓸 수 없어요'); return; }
    locating = true;
    locateBtn.disabled = true;
    say('위치를 찾는 중…');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        locating = false; locateBtn.disabled = false;
        if (closed) return;
        const hit = nearestPlace(pos.coords.latitude, pos.coords.longitude, table);
        if (!hit) { say('가까운 장소가 없어요'); return; }
        say(`가장 가까운 곳: ${placeTitle(hit.place)} (${formatKm(hit.km)})`);
        setTimeout(() => { if (!closed) pick(hit.place); }, 800);
      },
      (err) => {
        locating = false; locateBtn.disabled = false;
        say(err.code === 1 ? '위치 권한이 꺼져 있어요. 브라우저에서 허용하면 쓸 수 있어요' : err.code === 3 ? '위치를 찾는 데 시간이 걸려요. 다시 눌러 주세요' : '지금은 위치를 알 수 없어요');
      },
      { timeout: 8000, maximumAge: 300000, enableHighAccuracy: false },
    );
  }
  locateBtn.addEventListener('click', locate);

  function cancel(): void { if (opts.cancelable) { close(); opts.onCancel?.(); } }
  function close(): void { help.dispose(); invite?.close(); closed = true; document.removeEventListener('keydown', onKey, true); backdrop.remove(); modalClosed(); }
  function onKey(ev: KeyboardEvent): void {
    if (invite?.isOpen()) return; // Esc는 초대 방 창만 닫는다(그 창이 직접 처리)
    if (help.isOpen()) { if (help.handleKey(ev.key)) { ev.preventDefault(); ev.stopPropagation(); } return; } // Esc는 안내 창만 닫는다
    if (ev.key === 'Escape' && opts.cancelable) { ev.preventDefault(); ev.stopPropagation(); cancel(); }
  }

  search.addEventListener('input', () => { query = search.value; renderTabs(); renderList(); });
  search.addEventListener('keydown', (ev) => {
    if (ev.key !== 'Enter') return;
    ev.preventDefault();
    const first = searchPlaces(table, query)[0];
    if (first) pick(first);
  });
  cancelBtn.addEventListener('click', cancel);
  document.addEventListener('keydown', onKey, true);

  root.append(backdrop);
  modalOpened();
  renderLive(); renderTabs(); renderList();
  if (!matchMedia?.('(pointer: coarse)').matches) search.focus(); // 터치에서는 키보드가 화면을 가리지 않게 자동 포커스하지 않는다

  return { setSummary(s) { summary = s; renderLive(); }, close };
}

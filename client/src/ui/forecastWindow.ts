import { getKmaForecast } from '../net/api';
import { currentRegionLabel, getCurrentPlace } from '../net/places';
import type { KmaForecast, KmaForecastDay } from '../protocol';
import { byId, el, modalClosed, modalOpened } from './dom';
import {
  amountOf, availableTabs, currentIndex, dateLabel, daySummary, emptyMessage, fmtDeg, fmtWind, footerText,
  hourAria, hourIcon, hourOf, initialTab, pickDay, popBarFill, scaleTemps, stepLinePixels, stepTab,
  TAB_LABEL, TABS, windArrowIndex, type ForecastTab,
} from './forecastModel';
import { arrowCanvas, graphCanvas, iconCanvas, popBarCanvas, textCanvas } from './pixelDraw';

/**
 * 시간대별 예보 창 (ADR-053). 게임 메뉴 같은 도트 창: 오늘/내일 탭, 시간별 칸(하늘 아이콘·기온 계단 그래프·강수확률 막대·강수량·바람).
 * 숫자·아이콘·화살표는 전광판의 비트맵을 canvas로 정수 배 확대해 그린다. 한글은 게임 폰트(Galmuri)·시스템 폰트.
 */

const PX = 3; // 논리 1픽셀 = 화면 3px (정수 배율)
const CELL = 20; // 칸 폭 = 20 논리 픽셀 = 60px
const GRAPH_H = 24;
const BAR_SEGS = 5;
const REFRESH_AFTER_MS = 30_000;
const C = {
  text: '#e8edf7', muted: '#8b95aa', temp: '#ffcf5a', cold: '#6fd8ff', rain: '#5cc8ff', off: '#2f3442',
  fill: '#4a3f22', dot: '#0a0d13', wind: '#c9d3e6',
};

export interface ForecastWindow { close(): void }
export interface ForecastWindowOptions {
  /** 창이 열리기 직전(게임 키 해제 등) */
  onOpen?: () => void;
  /** '현황판 카드' 버튼: 창을 닫고 호출 */
  onGoBoard?: () => void;
}

let current: ForecastWindow | null = null;
let cache: { data: KmaForecast; at: number; region?: string } | null = null;

export function isForecastWindowOpen(): boolean { return current !== null; }

export function openForecastWindow(opts: ForecastWindowOptions = {}): ForecastWindow {
  if (current) return current;
  opts.onOpen?.();
  const root = byId('modal-root');
  const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;

  const regionNow = getCurrentPlace()?.place.region;
  if (cache && cache.region !== regionNow) cache = null; // 다른 지역 예보를 보여 주지 않는다
  let forecast: KmaForecast | null = cache?.data ?? null;
  let loading = true;
  let failed = false;
  let tab: ForecastTab = initialTab(forecast, Date.now());
  let userPicked = false;
  let closed = false;

  const closeBtn = el('button', { class: 'fc-x', text: '✕', attrs: { type: 'button', 'aria-label': '닫기', title: '닫기 (Esc)' } });
  const tabsEl = el('div', { class: 'fc-tabs', attrs: { role: 'tablist', 'aria-label': '날짜' } });
  const summaryEl = el('div', { class: 'fc-summary', attrs: { 'aria-live': 'polite' } });
  const scrollEl = el('div', { class: 'fc-scroll', attrs: { tabindex: '0', role: 'region', 'aria-label': '시간대별 예보 (좌우로 스크롤)' } });
  const footTextEl = el('span', { class: 'fc-src' });
  const boardBtn = el('button', { class: 'fc-btn', text: '현황판 카드', attrs: { type: 'button' } });
  const footEl = el('div', { class: 'fc-foot' }, [footTextEl, ...(opts.onGoBoard ? [boardBtn] : [])]);

  const titleIcon = iconCanvas('partly', 3);
  titleIcon.classList.add('fc-title-icon');
  const head = el('div', { class: 'fc-title' }, [
    titleIcon,
    el('h2', { text: '시간대별 예보', attrs: { id: 'fc-title' } }),
    el('span', { class: 'fc-where', text: currentRegionLabel() }),
    closeBtn,
  ]);
  const inner = el('div', { class: 'fc-inner' }, [head, tabsEl, summaryEl, scrollEl, footEl]);
  const dialog = el('div', { class: 'fc-win', attrs: { role: 'dialog', 'aria-modal': 'true', 'aria-labelledby': 'fc-title' } }, [inner]);
  const backdrop = el('div', { class: 'backdrop fc-backdrop' }, [dialog]);

  // ---------------------------------------------------------------- 렌더

  const nowMs = (): number => Date.now();

  function renderTabs(): void {
    const ok = availableTabs(forecast, nowMs());
    tabsEl.hidden = ok.length === 0;
    tabsEl.replaceChildren(...TABS.map((t) => {
      const day = pickDay(forecast, t, nowMs());
      const b = el('button', {
        class: 'fc-tab',
        attrs: { type: 'button', role: 'tab', 'aria-selected': String(t === tab), 'data-tab': t, tabindex: t === tab ? '0' : '-1' },
      }, [el('span', { text: TAB_LABEL[t] }), el('small', { text: day ? dateLabel(day.date) : '' })]);
      b.disabled = !day;
      b.addEventListener('click', () => { userPicked = true; tab = t; render(); b.focus(); });
      return b;
    }));
  }

  function emptyView(): HTMLElement {
    const retry = el('button', { class: 'fc-btn', text: '다시 불러오기', attrs: { type: 'button' } });
    retry.addEventListener('click', () => { load(true); });
    const msg = loading ? '예보를 불러오는 중…' : emptyMessage(failed ? null : forecast);
    return el('div', { class: `fc-empty${loading ? ' loading' : ''}` }, [
      iconCanvas('unknown', 6),
      el('p', { text: msg }),
      ...(loading ? [] : [retry]),
    ]);
  }

  function summaryView(day: KmaForecastDay): HTMLElement {
    const s = daySummary(day);
    const temps = el('div', { class: 'fc-temps', attrs: { 'aria-label': `최저 ${fmtDeg(s.min)} 최고 ${fmtDeg(s.max)}` } }, [
      el('span', { class: 'fc-k', text: '최저' }), textCanvas(fmtDeg(s.min), C.cold, 3),
      el('span', { class: 'fc-slash', text: '/' }),
      el('span', { class: 'fc-k', text: '최고' }), textCanvas(fmtDeg(s.max), C.temp, 3),
    ]);
    return el('div', { class: 'fc-sum-in' }, [
      iconCanvas(s.icon, 5),
      el('div', { class: 'fc-sum-main' }, [
        temps,
        el('div', { class: 'fc-sum-sub', text: `대표 ${s.label}${s.maxPop !== null ? ` · 최대 강수확률 ${s.maxPop}%` : ''}` }),
      ]),
    ]);
  }

  function gridView(day: KmaForecastDay): HTMLElement {
    const hours = day.hours;
    const cur = currentIndex(day, nowMs());
    const grid = el('div', { class: 'fc-grid', attrs: { role: 'group', 'aria-label': `${dateLabel(day.date)} 시간대별` } });
    grid.style.setProperty('--n', String(hours.length));
    const cell = (cls: string, kids: (HTMLElement | string)[], i = -1): HTMLElement => {
      const c = el('div', { class: `fc-c ${cls}${i === cur && i >= 0 ? ' now' : ''}` }, kids);
      return c;
    };
    const label = (text: string): HTMLElement => el('div', { class: 'fc-c fc-lab', text });

    // 시각
    grid.append(label('시각'));
    hours.forEach((h, i) => {
      const hr = hourOf(h.time);
      const c = cell('fc-time', [
        el('span', { class: 'fc-tag', text: i === cur ? '지금' : '' }),
        textCanvas(hr === null ? '?' : String(hr), i === cur ? C.temp : C.text, 2),
      ], i);
      c.setAttribute('role', 'text');
      c.setAttribute('aria-label', hourAria(h));
      c.title = hourAria(h);
      grid.append(c);
    });
    // 하늘 아이콘
    grid.append(label('날씨'));
    hours.forEach((h, i) => grid.append(cell('fc-icon', [iconCanvas(hourIcon(h), 4)], i)));
    // 기온 계단 그래프(칸 전체에 걸쳐 한 장)
    grid.append(el('div', { class: 'fc-c fc-lab fc-lab-graph', text: '' }));
    const ys = scaleTemps(hours.map((h) => h.temp_c), GRAPH_H);
    const graph = el('div', { class: 'fc-graph' });
    graph.style.gridColumn = '2 / -1';
    if (cur >= 0) {
      const col = el('div', { class: 'fc-nowcol' });
      col.style.left = `${cur * CELL * PX}px`;
      graph.append(col);
    }
    graph.append(graphCanvas(stepLinePixels(ys, CELL), ys, CELL, GRAPH_H, PX, { line: C.temp, fill: C.fill, dot: C.dot }));
    grid.append(graph);
    // 기온 숫자
    grid.append(label('기온'));
    hours.forEach((h, i) => grid.append(cell('fc-temp', [textCanvas(fmtDeg(h.temp_c), C.temp, 2)], i)));
    // 강수확률 막대 + %
    grid.append(label('강수확률'));
    hours.forEach((h, i) => grid.append(cell('fc-pop', [
      popBarCanvas(popBarFill(h.pop, BAR_SEGS), BAR_SEGS, 3, C.rain, C.off),
      textCanvas(h.pop === null ? '-' : `${h.pop}%`, h.pop !== null && h.pop >= 60 ? C.rain : C.muted, 2),
    ], i)));
    // 강수량(눈이면 cm)
    grid.append(label('강수'));
    hours.forEach((h, i) => {
      const a = amountOf(h);
      grid.append(cell('fc-rain', [
        textCanvas(a.text, a.text === '-' ? C.muted : C.rain, 2),
        el('small', { text: a.text === '-' ? '' : a.unit }),
      ], i));
    });
    // 바람
    grid.append(label('바람 m/s'));
    hours.forEach((h, i) => {
      const idx = windArrowIndex(h.wind_dir_deg);
      grid.append(cell('fc-wind', [
        idx === null ? el('span', { class: 'fc-noarrow' }) : arrowCanvas(idx, C.wind, 3),
        textCanvas(fmtWind(h.wind_speed), C.text, 2),
      ], i));
    });
    return grid;
  }

  function render(): void {
    const day = pickDay(forecast, tab, nowMs());
    renderTabs();
    if (!forecast?.available || !day) {
      summaryEl.replaceChildren();
      summaryEl.hidden = true;
      scrollEl.replaceChildren(emptyView());
      scrollEl.classList.add('is-empty');
      footTextEl.textContent = forecast?.available ? '출처: 기상청' : '출처: 기상청 · 예보 없음';
      return;
    }
    scrollEl.classList.remove('is-empty');
    summaryEl.hidden = false;
    summaryEl.replaceChildren(summaryView(day));
    scrollEl.replaceChildren(gridView(day));
    const cur = currentIndex(day, nowMs());
    scrollEl.scrollLeft = cur >= 0 ? Math.max(0, (cur - 1) * CELL * PX) : 0;
    footTextEl.textContent = footerText(forecast);
    footEl.classList.toggle('stale', forecast.stale);
  }

  function load(force = false): void {
    if (!force && cache && Date.now() - cache.at < REFRESH_AFTER_MS) { loading = false; render(); return; }
    loading = true;
    failed = false;
    render();
    getKmaForecast()
      .then((f) => { cache = { data: f, at: Date.now(), region: regionNow }; forecast = f; failed = false; })
      .catch(() => { failed = true; })
      .finally(() => {
        loading = false;
        if (closed) return;
        if (!userPicked) tab = initialTab(forecast, nowMs());
        render();
        focusStart();
      });
  }

  function focusStart(): void {
    const sel = tabsEl.querySelector<HTMLElement>('.fc-tab[aria-selected="true"]:not(:disabled)');
    (sel ?? closeBtn).focus();
  }

  // ---------------------------------------------------------------- 입력

  function focusables(): HTMLElement[] {
    return [...dialog.querySelectorAll<HTMLElement>('button:not(:disabled), [tabindex="0"]')].filter((e) => !e.hidden && e.offsetParent !== null);
  }

  const onKey = (ev: KeyboardEvent): void => {
    if (ev.isComposing) return;
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); win.close(); return; }
    if ((ev.key === 'f' || ev.key === 'F' || ev.key === 'ㄹ') && !ev.metaKey && !ev.ctrlKey && !ev.altKey) {
      ev.preventDefault(); ev.stopPropagation(); win.close(); return; // 같은 키로 다시 누르면 닫는다
    }
    if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') {
      ev.preventDefault(); ev.stopPropagation();
      const next = stepTab(tab, ev.key);
      if (next !== tab && pickDay(forecast, next, nowMs())) { userPicked = true; tab = next; render(); focusTab(); }
      return;
    }
    if (ev.key === 'Tab') {
      const list = focusables();
      if (!list.length) { ev.preventDefault(); return; }
      const first = list[0];
      const last = list[list.length - 1];
      const a = document.activeElement;
      if (!dialog.contains(a)) { ev.preventDefault(); first.focus(); }
      else if (ev.shiftKey && a === first) { ev.preventDefault(); last.focus(); }
      else if (!ev.shiftKey && a === last) { ev.preventDefault(); first.focus(); }
    }
  };

  function focusTab(): void {
    tabsEl.querySelector<HTMLElement>('.fc-tab[aria-selected="true"]')?.focus();
  }

  // 마우스로 끌어서 가로 스크롤 (터치는 기본 스와이프)
  let drag: { x: number; left: number } | null = null;
  scrollEl.addEventListener('pointerdown', (ev) => {
    if (ev.pointerType !== 'mouse' || ev.button !== 0) return;
    drag = { x: ev.clientX, left: scrollEl.scrollLeft };
    scrollEl.setPointerCapture(ev.pointerId);
    scrollEl.classList.add('drag');
  });
  scrollEl.addEventListener('pointermove', (ev) => { if (drag) scrollEl.scrollLeft = drag.left - (ev.clientX - drag.x); });
  const endDrag = (): void => { drag = null; scrollEl.classList.remove('drag'); };
  scrollEl.addEventListener('pointerup', endDrag);
  scrollEl.addEventListener('pointercancel', endDrag);

  const win: ForecastWindow = {
    close() {
      if (closed) return;
      closed = true;
      window.removeEventListener('keydown', onKey, true);
      backdrop.remove();
      modalClosed();
      if (current === win) current = null;
      opener?.focus?.();
    },
  };
  closeBtn.addEventListener('click', () => win.close());
  boardBtn.addEventListener('click', () => { win.close(); opts.onGoBoard?.(); });
  backdrop.addEventListener('pointerdown', (ev) => { if (ev.target === backdrop) win.close(); });
  window.addEventListener('keydown', onKey, true);
  root.append(backdrop);
  modalOpened();
  current = win;
  render();
  focusStart();
  load();
  return win;
}

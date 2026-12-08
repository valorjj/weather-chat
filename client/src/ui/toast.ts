import { byId, el } from './dom';

let timer: number | undefined;

/** 캔버스 하단 중앙의 짧은 안내 */
export function showToast(message: string, ms = 2500): void {
  const root = byId('toast');
  root.replaceChildren(el('span', { text: message }));
  root.hidden = false;
  window.clearTimeout(timer);
  timer = window.setTimeout(() => { root.hidden = true; }, ms);
}

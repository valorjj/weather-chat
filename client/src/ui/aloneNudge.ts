import { placeTitle } from '../net/places';
import { byId, el } from './dom';
import type { Together } from './togetherModel';
import './aloneNudge.css';

export interface AloneNudge {
  show(t: Together): void;
  hide(): void;
}

/** 광장에 나 혼자일 때 위쪽에 띄우는 '지금 ○○에 N명 있어요 · 가기' 띠(ADR-131). 누르면 onGo, ×는 onDismiss */
export function setupAloneNudge(onGo: (t: Together) => void, onDismiss: (t: Together) => void): AloneNudge {
  let cur: Together | null = null;
  const name = el('span', { class: 'nt-name' });
  const a = el('span', { class: 'nt-a' }, [el('span', { class: 'nt-pre', text: '지금 ' }), name, el('span', { class: 'nt-pre', text: '에' })]); // 모바일은 폭이 좁아 '지금'·'에'를 뺀다
  const b = el('span', { class: 'nt-b' });
  const go = el('button', { class: 'nt-go', attrs: { type: 'button' } }, [a, ' ', b]);
  const x = el('button', { class: 'nt-x', text: '✕', attrs: { type: 'button', 'aria-label': '안내 닫기', title: '닫기' } });
  const root = el('div', { class: 'alone-nudge', attrs: { id: 'alone-nudge', role: 'status' } }, [go, x]);
  root.hidden = true;
  go.addEventListener('click', () => { if (cur) onGo(cur); });
  x.addEventListener('click', () => { const t = cur; hide(); if (t) onDismiss(t); });
  byId('stage').append(root);
  function hide(): void { cur = null; root.hidden = true; }
  return {
    hide,
    show(t) {
      const same = cur?.place.id === t.place.id && cur.count === t.count;
      cur = t;
      if (same && !root.hidden) return;
      const title = placeTitle(t.place);
      name.textContent = title;
      b.replaceChildren(`${t.count}명`, el('span', { class: 'nt-pre', text: ' 있어요' }), ' · 가기'); // 모바일은 카드 버튼에 자리를 내줘 '있어요'를 뺀다
      go.setAttribute('aria-label', `지금 ${title}에 ${t.count}명 있어요. 누르면 그곳으로 가요`);
      root.hidden = false;
    },
  };
}

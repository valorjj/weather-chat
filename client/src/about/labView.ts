// 'vLLM 실험실' 섹션 화면 코드: 실험 4개를 질문 → 도트 막대 → 결론 카드로 그린다(막대는 resilienceView와 같은 CSS 도트 줄무늬).
import { barRatio } from './resilience';
import { EXPERIMENTS, LAB_CONDITION, LAB_MONITORING, SHOTS } from './labData';

function h<K extends keyof HTMLElementTagNameMap>(tag: K, cls: string | undefined, content: string | undefined, parent: Element): HTMLElementTagNameMap[K] {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (content !== undefined) n.textContent = content;
  parent.appendChild(n);
  return n;
}

export function initLab(): void {
  const root = document.getElementById('lab-experiments');
  if (!root) return;
  const cond = document.getElementById('lab-condition');
  if (cond) cond.textContent = LAB_CONDITION;
  const mon = document.getElementById('lab-monitoring');
  if (mon) mon.textContent = LAB_MONITORING;
  EXPERIMENTS.forEach((e, i) => {
    const card = h('article', 'rz-card lab-card', undefined, root);
    card.setAttribute('aria-labelledby', `lab-h${i}`);
    h('h3', undefined, e.title, card).id = `lab-h${i}`;
    const q = h('p', 'lab-q', undefined, card);
    h('b', undefined, '질문 ', q);
    q.append(e.question);
    for (const c of e.charts) {
      const fig = h('figure', 'rz-bars lab-chart', undefined, card);
      h('figcaption', 'rz-bar-title', c.title, fig);
      const rows = h('div', 'rz-rows', undefined, fig);
      for (const r of c.rows) {
        const row = h('div', 'rz-row', undefined, rows);
        h('span', 'rz-rowlab', r.label, row);
        const col = h('div', 'rz-cols', undefined, row);
        for (const b of r.bars) {
          const line = h('div', `rz-bar lab-bar t-${b.tone}`, undefined, col);
          h('span', 'rz-name', b.name, line);
          const track = h('span', 'rz-track', undefined, line);
          track.setAttribute('aria-hidden', 'true');
          h('span', 'rz-fill', undefined, track).style.width = `${(barRatio(b.value, c.max) * 100).toFixed(2)}%`;
          h('span', 'rz-val', b.text, line);
        }
      }
    }
    const v = h('p', 'rz-status lab-verdict', undefined, card);
    h('b', undefined, '결론 ', v);
    v.append(e.verdict);
    h('p', 'lab-status', e.status, card);
  });
  const shots = document.getElementById('lab-shots');
  for (const s of SHOTS) {
    if (!shots) break;
    const fig = h('figure', 'lab-shot', undefined, shots);
    const frame = h('div', 'lab-monitor', undefined, fig);
    const bar = h('div', 'lab-monbar', undefined, frame);
    for (let i = 0; i < 3; i++) h('i', undefined, undefined, bar);
    h('span', undefined, s.title, bar);
    const a = h('a', 'lab-screen', undefined, frame);
    a.href = `/assets/about/${s.file}`;
    a.target = '_blank';
    a.rel = 'noopener';
    a.setAttribute('aria-label', `${s.title} 큰 그림 열기(새 탭)`);
    const img = h('img', undefined, undefined, a);
    img.src = `/assets/about/${s.file}`;
    img.alt = s.alt;
    img.width = 900;
    img.height = 204;
    img.loading = 'lazy';
    h('figcaption', undefined, s.caption, fig);
  }
}

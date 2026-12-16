// '지하 기계실' 새 방들의 화면 코드(바닐라 DOM). 장식은 CSS 도트(about.css)이고 글은 engineData.ts에서만 온다.
import {
  CARDS, CI, COUNT_NOTE, DEPLOY_FLOW, DEPLOY_LEAD, DEPLOY_NOTE, HARNESS_LEAD, HARNESS_NOTE, INCIDENT, INCIDENT_LEAD, INCIDENT_TITLE,
  K8S_IF, K8S_LEAD, K8S_NOTE, K8S_TITLE, K8S_WHY, LAYERS, ROOMS, TEST_PYRAMID,
} from './engineData';

function h<K extends keyof HTMLElementTagNameMap>(tag: K, cls: string | undefined, content: string | undefined, parent: Element): HTMLElementTagNameMap[K] {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (content !== undefined) n.textContent = content;
  parent.appendChild(n);
  return n;
}
const $ = (id: string) => document.getElementById(id);
function setText(id: string, s: string): void {
  const n = $(id);
  if (n) n.textContent = s;
}

/** 입구 안내판: 층 이름 + 핵심 숫자, 누르면 그 층으로 */
function renderSign(): void {
  const root = $('sign-board');
  if (!root) return;
  for (const r of ROOMS) {
    const a = h('a', 'sign-row', undefined, root);
    a.href = `#${r.id}`;
    h('span', 'floor', r.floor, a);
    h('span', 'sign-name', r.title, a);
    h('span', 'sign-key', r.key, a);
  }
}

/** B2: 8겹 방어선을 위에서 아래로 쌓인 층으로 */
function renderLayers(): void {
  setText('harness-lead', HARNESS_LEAD);
  setText('harness-note', HARNESS_NOTE);
  const root = $('harness-layers');
  if (!root) return;
  h('li', 'layer-cap in', '자유 문장 한 줄', root);
  LAYERS.forEach((l, i) => {
    const li = h('li', 'layer', undefined, root);
    li.style.setProperty('--i', String(i));
    h('span', 'layer-no', String(i + 1), li);
    const body = h('div', 'layer-body', undefined, li);
    h('h4', 'layer-name', l.name, body);
    const guard = h('p', 'layer-guard', undefined, body);
    h('b', undefined, '막는 것 ', guard);
    guard.append(l.guards);
    h('p', 'layer-more', l.more, body);
    h('code', 'layer-code', l.code, body);
  });
  h('li', 'layer-cap out', '언제나 같은 모양의 정형 JSON', root);
}

/** B3: 도트 블록 피라미드(꼭대기가 좁다) + CI 깃발 */
function renderPyramid(): void {
  const root = $('test-pyramid');
  if (!root) return;
  const flag = h('div', 'pyr-flag', undefined, root);
  h('span', 'pyr-pole', undefined, flag).setAttribute('aria-hidden', 'true');
  const ft = h('div', 'pyr-flagtext', undefined, flag);
  h('b', undefined, CI.title, ft);
  const steps = h('span', 'pyr-steps', undefined, ft);
  for (const s of CI.steps) h('code', undefined, s, steps);
  TEST_PYRAMID.forEach((t, i) => {
    const row = h('div', `pyr-row r${i}`, undefined, root);
    const blk = h('div', 'pyr-block', undefined, row);
    h('b', 'pyr-count', t.count, blk);
    h('span', 'pyr-name', t.name, blk);
    h('p', 'pyr-note', t.note, row);
  });
  setText('ci-note', CI.note);
  setText('count-note', COUNT_NOTE);
}

/** B6: 도트 타임라인(세로, 모바일에서도 그대로) */
function renderIncident(): void {
  setText('incident-title', INCIDENT_TITLE);
  setText('incident-lead', INCIDENT_LEAD);
  const root = $('incident-line');
  if (!root) return;
  for (const b of INCIDENT) {
    const li = h('li', `beat t-${b.tone}`, undefined, root);
    h('span', 'beat-node', undefined, li).setAttribute('aria-hidden', 'true');
    h('time', 'beat-when', b.when, li);
    const box = h('div', 'beat-box', undefined, li);
    h('h4', undefined, b.title, box);
    h('p', undefined, b.text, box);
  }
}

/** B7: 배포 흐름(컨베이어) + k8s 카드 */
function renderOps(): void {
  setText('deploy-lead', DEPLOY_LEAD);
  setText('deploy-note', DEPLOY_NOTE);
  const flow = $('deploy-flow');
  if (flow) {
    for (const s of DEPLOY_FLOW) {
      const li = h('li', s.auto ? 'dep auto' : 'dep hand', undefined, flow);
      h('b', undefined, s.step, li);
      h('span', undefined, s.text, li);
      h('i', 'dep-tag', s.auto ? '자동' : '사람', li);
    }
  }
  setText('k8s-title', K8S_TITLE);
  setText('k8s-lead', K8S_LEAD);
  setText('k8s-note', K8S_NOTE);
  const why = $('k8s-why');
  if (why) for (const w of K8S_WHY) h('li', undefined, w, why);
  const ifs = $('k8s-if');
  if (ifs) {
    for (const k of K8S_IF) {
      const row = h('div', 'k8s-unit', undefined, ifs);
      h('b', undefined, k.unit, row);
      h('span', undefined, k.how, row);
    }
  }
}

/** B8: 선택지 / 고른 것 / 버린 이유 카드 */
function renderCards(): void {
  const root = $('decision-cards');
  if (!root) return;
  for (const c of CARDS) {
    const card = h('article', 'dcard', undefined, root);
    const head = h('header', undefined, undefined, card);
    h('span', 'adr-id', c.adr, head);
    h('h4', undefined, c.title, head);
    for (const [label, text, cls] of [
      ['선택지', c.options, 'opt'],
      ['고른 것', c.chosen, 'pick'],
      ['버린 이유', c.why, 'drop'],
    ] as const) {
      const p = h('p', `dline ${cls}`, undefined, card);
      h('b', undefined, label, p);
      p.append(text);
    }
  }
}

export function initEngine(): void {
  renderSign();
  renderLayers();
  renderPyramid();
  renderIncident();
  renderOps();
  renderCards();
}

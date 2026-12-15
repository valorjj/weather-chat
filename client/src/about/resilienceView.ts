// '몰리거나 고장 나도' 도해 4종의 화면 코드(바닐라 SVG/DOM). 외부 이미지 없이 코드로 그린 도트이며,
// 팔레트·외곽선은 구성도(diagram.ts)를 그대로 쓴다. 움직임은 prefers-reduced-motion이면 모두 끈다.
import { OUTLINE, PALETTE } from './diagram';
import type { Palette } from './data';
import { allocate, barRatio, faultById, landing, summarize } from './resilience';
import {
  AFTER, BAR_GROUPS, BEFORE, CHAIRS, DEFAULT_VISITORS, ENTRY_LABEL, FAULTS, GLOSSARY, MAX_VISITORS, STAIRS, VISITOR_PRESETS, WINDOWS,
  type StairNode,
} from './resilienceData';

const NS = 'http://www.w3.org/2000/svg';
type Attrs = Record<string, string | number>;

function el<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Attrs = {}, parent?: Element): SVGElementTagNameMap[K] {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  parent?.appendChild(node);
  return node;
}
function html<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, content?: string, parent?: Element): HTMLElementTagNameMap[K] {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (content !== undefined) n.textContent = content;
  parent?.appendChild(n);
  return n;
}
function text(parent: Element, x: number, y: number, s: string, cls = 'rz-t', anchor: 'start' | 'middle' | 'end' = 'start'): SVGTextElement {
  const t = el('text', { x, y, class: cls, 'text-anchor': anchor }, parent);
  t.textContent = s;
  return t;
}
function newSvg(w: number, h: number, label: string, uid: string): SVGSVGElement {
  const svg = el('svg', { viewBox: `0 0 ${w} ${h}`, role: 'img', 'aria-label': label, 'shape-rendering': 'crispEdges' });
  svg.classList.add('rz-svg');
  const defs = el('defs', {}, svg);
  const pat = el('pattern', { id: `dither-${uid}`, width: 4, height: 4, patternUnits: 'userSpaceOnUse' }, defs);
  el('rect', { x: 0, y: 0, width: 2, height: 2, fill: '#000', opacity: 0.1 }, pat);
  el('rect', { x: 2, y: 2, width: 2, height: 2, fill: '#000', opacity: 0.1 }, pat);
  return svg;
}

/** 윗면 띠가 있는 도트 판(앞면 x,y,w,h). 팔레트·외곽선은 구성도와 같다. */
function slab(parent: Element, uid: string, x: number, y: number, w: number, h: number, pal: Palette, top = 6): SVGGElement {
  const [t, l] = PALETTE[pal];
  const g = el('g', { class: 'rz-slab' }, parent);
  const edge = { stroke: OUTLINE, 'stroke-width': 2, 'stroke-linejoin': 'round' };
  el('rect', { x, y, width: w, height: h, fill: l, ...edge, class: 'face' }, g);
  el('rect', { x, y, width: w, height: h, fill: `url(#dither-${uid})`, stroke: 'none' }, g);
  el('rect', { x, y: y - top, width: w, height: top, fill: t, ...edge, class: 'face' }, g);
  return g;
}

const SHIRTS = ['#ff9ccf', '#8cc2ff', '#7fe3d6', '#ffd966', '#b7a6ff', '#ff8a80', '#ffbc73', '#a8e08a'];
const HAIRS = ['#2b2233', '#5a3a28', '#1d2a3a', '#7a4b2a'];
const U = 3; // 도트 한 칸 = 3px

/** 5x9칸 도트 사람(15x27px). */
function person(parent: Element, x: number, y: number, i: number): SVGGElement {
  const pos = el('g', { transform: `translate(${x} ${y})` }, parent);
  // 위아래 흔들림(CSS transform)이 위치 지정을 덮어쓰지 않도록 안쪽 그룹에만 건다
  const g = el('g', { class: 'rz-person', style: `--d:${((i * 7) % 10) * 0.12}s` }, pos);
  const r = (cx: number, cy: number, cw: number, ch: number, fill: string) =>
    el('rect', { x: cx * U, y: cy * U, width: cw * U, height: ch * U, fill, stroke: OUTLINE, 'stroke-width': 1 }, g);
  r(1, 0, 3, 1, HAIRS[i % HAIRS.length]!);
  r(1, 1, 3, 2, '#ffd9b3');
  r(0, 3, 5, 3, SHIRTS[i % SHIRTS.length]!);
  r(1, 6, 1, 3, '#2b3350');
  r(3, 6, 1, 3, '#2b3350');
  return pos;
}

// ────────────────────────────── ① GPU 매표소
function initQueue(motion: boolean): void {
  const fig = document.getElementById('rz-queue-fig');
  const ctl = document.getElementById('rz-queue-ctl');
  const status = document.getElementById('rz-queue-status');
  if (!fig || !ctl || !status) return;
  const svg = newSvg(440, 276, 'GPU 매표소 그림: 창구 8칸, 대기 의자 16칸, 넘치면 빠른 창구(규칙 정리기)로 바로 이동', 'q');
  fig.appendChild(svg);
  const stat = el('g', {}, svg);
  const dyn = el('g', {}, svg);
  const cellX = (i: number) => 8 + i * 54;

  text(stat, 8, 18, `GPU 창구 ${WINDOWS}칸 (동시에 AI가 처리)`);
  text(stat, 8, 104, `대기 의자 ${CHAIRS}칸 (대기)`);
  text(stat, 8, 210, '빠른 창구 = 규칙 정리기 (기다림 없음)');
  const cnt = [text(stat, 432, 18, '', 'rz-t rz-n', 'end'), text(stat, 432, 104, '', 'rz-t rz-n', 'end'), text(stat, 432, 210, '', 'rz-t rz-n', 'end')];
  const full = el('g', { class: 'rz-full' }, stat);
  el('rect', { x: 236, y: 91, width: 60, height: 17, fill: '#d65a52', stroke: OUTLINE, 'stroke-width': 2 }, full);
  text(full, 266, 105, '만석!', 'rz-t rz-tag', 'middle');

  const row = html('div', 'rz-slider', undefined, ctl);
  const lab = html('label', 'rz-lab-in', '동시 접속자(동시에 제보하는 사람)', row);
  lab.htmlFor = 'rz-n';
  const slider = html('input', undefined, undefined, row);
  slider.type = 'range';
  slider.id = 'rz-n';
  slider.min = '1';
  slider.max = String(MAX_VISITORS);
  slider.value = String(DEFAULT_VISITORS);
  const out = html('output', 'rz-out', '', row);
  out.htmlFor = 'rz-n';
  const presets = html('div', 'rz-presets', undefined, ctl);
  presets.setAttribute('role', 'group');
  presets.setAttribute('aria-label', '접속자 수 빠른 선택');
  const presetBtns = VISITOR_PRESETS.map((p) => {
    const b = html('button', 'ctl rz-btn', p.label, presets);
    b.type = 'button';
    b.dataset.n = String(p.n);
    b.addEventListener('click', () => {
      slider.value = String(p.n);
      draw(p.n);
    });
    return b;
  });

  function draw(n: number): void {
    const a = allocate(n);
    dyn.replaceChildren();
    // 사람을 먼저, 판을 나중에 그려 사람이 창구·의자 뒤에 있는 것처럼 보이게 한다
    for (let i = 0; i < WINDOWS; i++) {
      if (i < a.windows) person(dyn, cellX(i) + 16, 28, i);
      slab(dyn, 'q', cellX(i), 58, 46, 14, i < a.windows ? 'yellow' : 'pink');
    }
    for (let i = 0; i < CHAIRS; i++) {
      const rowI = Math.floor(i / 8), col = i % 8;
      const y = 112 + rowI * 42;
      if (i < a.chairs) person(dyn, cellX(col) + 16, y, i + 8);
      slab(dyn, 'q', cellX(col) + 4, y + 18, 38, 10, 'gray', 4);
    }
    slab(dyn, 'q', 8, 222, 424, 12, 'teal');
    for (let i = 0; i < a.fast; i++) person(dyn, 8 + i * 26, 240, i + 3);
    cnt[0]!.textContent = `${a.windows}/${WINDOWS}`;
    cnt[1]!.textContent = `${a.chairs}/${CHAIRS}`;
    cnt[2]!.textContent = `${a.fast}명`;
    full.classList.toggle('on', a.chairs === CHAIRS);
    status!.textContent = summarize(n);
    slider.setAttribute('aria-valuetext', summarize(n));
    out.textContent = `${n}명`;
    for (const b of presetBtns) b.setAttribute('aria-pressed', String(Number(b.dataset.n) === n));
  }
  slider.addEventListener('input', () => draw(Number(slider.value)));
  svg.classList.toggle('rz-still', !motion);
  draw(DEFAULT_VISITORS);
}

// ────────────────────────────── ② 3단 안전망 계단
function initStairs(motion: boolean): void {
  const fig = document.getElementById('rz-stairs-fig');
  const ctl = document.getElementById('rz-stairs-ctl');
  const status = document.getElementById('rz-stairs-status');
  if (!fig || !ctl || !status) return;
  const svg = newSvg(400, 316, '3단 안전망 계단 그림: 1단 AI 정리, 2단 규칙 정리기, 3단 기본 카드. 제보 공이 단계를 내려가며 안전하게 착지', 's');
  fig.appendChild(svg);

  const pos: Record<StairNode, { x: number; y: number; w: number; h: number; pal: Palette }> = {
    entry: { x: 10, y: 24, w: 120, h: 22, pal: 'blue' },
    vllm: { x: 10, y: 96, w: 220, h: 44, pal: 'yellow' },
    rules: { x: 90, y: 176, w: 220, h: 44, pal: 'teal' },
    card: { x: 170, y: 256, w: 220, h: 44, pal: 'gray' },
  };
  const nodes: StairNode[] = ['entry', 'vllm', 'rules', 'card'];
  const blocks = new Map<StairNode, SVGGElement>();
  const tags = new Map<StairNode, SVGGElement>();
  const edge = { stroke: OUTLINE, 'stroke-width': 2 };
  for (const node of nodes) {
    const p = pos[node];
    const g = el('g', { class: 'rz-step' }, svg);
    slab(g, 's', p.x, p.y, p.w, p.h, p.pal);
    if (node === 'entry') text(g, p.x + p.w / 2, p.y + 16, ENTRY_LABEL, 'rz-t', 'middle');
    else {
      const s = STAIRS.find((x) => x.node === node)!;
      text(g, p.x + 10, p.y + 19, s.title, 'rz-t');
      text(g, p.x + 10, p.y + 37, s.sub, 'rz-t rz-sub');
    }
    blocks.set(node, g);
  }
  for (const node of nodes) tags.set(node, el('g', {}, svg));
  const ball = el('g', { class: 'rz-ball' }, svg);
  el('rect', { x: -6, y: -12, width: 12, height: 12, fill: '#f0c85a', ...edge }, ball);
  el('rect', { x: -2, y: -9, width: 4, height: 4, fill: '#fff6d6' }, ball);
  const place = (n: StairNode) => {
    const p = pos[n];
    ball.style.transform = `translate(${p.x + (n === 'entry' ? 60 : 110)}px, ${p.y - 6}px)`;
  };

  function setTag(node: StairNode, ok: boolean, note: string): void {
    const g = tags.get(node)!;
    g.replaceChildren();
    const label = `${ok ? '✓' : '✕'} ${note}`;
    const w = Math.max(48, label.length * 14 + 12);
    const p = pos[node];
    const x = node === 'entry' ? p.x + p.w + 10 : p.x + p.w - w;
    const y = node === 'entry' ? p.y - 4 : p.y - 26;
    el('rect', { x, y, width: w, height: 18, fill: ok ? '#3fb0a4' : '#d65a52', ...edge }, g);
    text(g, x + w / 2, y + 15, label, 'rz-t rz-tag', 'middle');
  }

  const group = html('div', 'rz-presets', undefined, ctl);
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', '고장 상황 고르기');
  let timers: number[] = [];
  function run(id: string): void {
    for (const t of timers) window.clearTimeout(t);
    timers = [];
    const f = faultById(id);
    const visited = new Set(f.hops.map((h) => h.node));
    for (const [n, g] of blocks) {
      g.classList.remove('land', 'fail', 'passed');
      g.classList.toggle('dim', !visited.has(n));
    }
    for (const g of tags.values()) g.replaceChildren();
    const mark = (i: number) => {
      const h = f.hops[i]!;
      setTag(h.node, h.ok, h.note);
      blocks.get(h.node)!.classList.add(h.ok && i === f.hops.length - 1 ? 'land' : h.ok ? 'passed' : 'fail');
    };
    const name = (n: StairNode) => (n === 'entry' ? ENTRY_LABEL : STAIRS.find((s) => s.node === n)!.title.replace(/^\d단 /, ''));
    status!.textContent = `${f.caption} 경로: ${f.hops.map((h) => `${name(h.node)} ${h.ok ? '✓' : '✕'} ${h.note}`).join(' → ')}`;
    for (const b of btns) b.setAttribute('aria-pressed', String(b.dataset.id === id));
    if (!motion) {
      f.hops.forEach((_, i) => mark(i));
      place(landing(f).node);
      return;
    }
    place('entry');
    f.hops.forEach((h, i) => {
      timers.push(window.setTimeout(() => place(h.node), i * 850));
      timers.push(window.setTimeout(() => mark(i), i * 850 + 520));
    });
  }
  const btns = FAULTS.map((f) => {
    const b = html('button', 'ctl rz-btn', f.label, group);
    b.type = 'button';
    b.dataset.id = f.id;
    b.addEventListener('click', () => run(f.id));
    return b;
  });
  svg.classList.toggle('rz-still', !motion);
  run('normal');
}

// ────────────────────────────── ③ 실측 부하 막대 그래프
function initBars(): void {
  const root = document.getElementById('rz-bars');
  if (!root) return;
  for (const g of BAR_GROUPS) {
    const fig = html('figure', 'rz-bars', undefined, root);
    html('figcaption', 'rz-bar-title', g.title, fig);
    html('p', 'rz-cond', g.condition, fig);
    const rows = html('div', 'rz-rows', undefined, fig);
    for (const r of g.rows) {
      const row = html('div', 'rz-row', undefined, rows);
      html('span', 'rz-rowlab', r.label, row);
      const col = html('div', 'rz-cols', undefined, row);
      for (const b of r.bars) {
        const line = html('div', `rz-bar n-${g.id === 'gpu' || g.id === 'ws' ? b.name : g.id}`, undefined, col);
        html('span', 'rz-name', b.name, line);
        const track = html('span', 'rz-track', undefined, line);
        track.setAttribute('aria-hidden', 'true');
        html('span', 'rz-fill', undefined, track).style.width = `${(barRatio(b.value, g.max) * 100).toFixed(2)}%`;
        html('span', 'rz-val', b.text, line);
      }
    }
    if (g.mark) html('p', 'rz-markline', `막대 오른쪽 끝 = ${g.mark.label}`, fig);
  }
}

// ────────────────────────────── ④ 비동기 전/후 타임라인
function initTimeline(motion: boolean): void {
  const fig = document.getElementById('rz-async-fig');
  if (!fig) return;
  const svg = newSvg(440, 344, '비동기 전후 비교 그림: 전에는 제보 후 2~3초 모래시계로 기다렸고, 후에는 접수 후 Redis Stream 우편함, 워커, Redis Pub/Sub 방송, WebSocket 순서로 결과가 도착', 'a');
  fig.appendChild(svg);
  const edge = { stroke: OUTLINE, 'stroke-width': 2 };
  const arrow = (x1: number, y1: number, x2: number, y2: number) => {
    const dx = Math.sign(x2 - x1), dy = Math.sign(y2 - y1);
    el('line', { x1, y1, x2, y2, stroke: '#8e90aa', 'stroke-width': 4 }, svg);
    el('polygon', { points: `${x2 + dx * 6},${y2 + dy * 6} ${x2 - dy * 6 - dx * 2},${y2 + dx * 6 - dy * 2} ${x2 + dy * 6 - dx * 2},${y2 - dx * 6 - dy * 2}`, fill: '#8e90aa' }, svg);
  };

  text(svg, 8, 16, BEFORE.title, 'rz-t rz-h');
  const bx = [10, 165, 320];
  const bp: Palette[] = ['blue', 'pink', 'yellow'];
  BEFORE.nodes.forEach((n, i) => {
    slab(svg, 'a', bx[i]!, 40, 110, 34, bp[i]!);
    text(svg, bx[i]! + 55, 62, n, 'rz-t', 'middle');
  });
  arrow(124, 57, 160, 57);
  arrow(279, 57, 315, 57);
  const hg = el('g', { class: 'rz-hour', transform: 'translate(24 84)' }, svg);
  const sand: Array<[number, number, number, number, string]> = [[0, 0, 5, 1, '#eef1f7'], [1, 1, 3, 1, '#ffd966'], [2, 2, 1, 2, '#ffd966'], [1, 4, 3, 1, '#ffd966'], [0, 5, 5, 1, '#eef1f7']];
  for (const [cx, cy, cw, ch, c] of sand) el('rect', { x: cx * 3, y: cy * 3, width: cw * 3, height: ch * 3, fill: c, stroke: OUTLINE, 'stroke-width': 1 }, hg);
  text(svg, 52, 100, '2~3초 멈춤 (길면 최대 8초)', 'rz-t rz-sub');
  el('rect', { x: 10, y: 112, width: 420, height: 18, fill: '#d65a52', ...edge }, svg);
  text(svg, 220, 126, BEFORE.bar, 'rz-t rz-tag', 'middle');

  text(svg, 8, 160, AFTER.title, 'rz-t rz-h');
  const ax = [10, 165, 320];
  const cell = (i: number) => (i < 3 ? { x: ax[i]!, y: 174 } : { x: ax[5 - i]!, y: 250 });
  const apal: Palette[] = ['blue', 'pink', 'red', 'yellow', 'violet', 'pink'];
  AFTER.nodes.forEach((n, i) => {
    const c = cell(i);
    slab(svg, 'a', c.x, c.y, 110, 44, apal[i]!);
    text(svg, c.x + 55, c.y + 20, n.title, 'rz-t', 'middle');
    text(svg, c.x + 55, c.y + 37, n.sub, 'rz-t rz-sub2', 'middle');
    el('rect', { x: c.x - 4, y: c.y - 16, width: 18, height: 18, fill: '#f0c85a', ...edge }, svg);
    text(svg, c.x + 5, c.y - 2, String(n.n), 'rz-t rz-num', 'middle');
  });
  arrow(124, 196, 160, 196);
  arrow(279, 196, 315, 196);
  arrow(375, 224, 375, 244);
  arrow(316, 272, 280, 272);
  arrow(161, 272, 125, 272);
  const segs: Array<[number, number, string, string]> = [[10, 70, '#3fb0a4', AFTER.bars[0]!.text], [80, 250, '#444a62', AFTER.bars[1]!.text], [330, 100, '#4f87d1', AFTER.bars[2]!.text]];
  for (const [x, w, fill, label] of segs) {
    el('rect', { x, y: 312, width: w, height: 18, fill, ...edge, ...(x === 80 ? { 'stroke-dasharray': '6 4' } : {}) }, svg);
    text(svg, x + w / 2, 326, label, 'rz-t rz-tag', 'middle');
  }

  if (motion) {
    const letter = (d: string, dur: number) => {
      const g = el('g', { class: 'rz-letter' }, svg);
      el('rect', { x: -7, y: -5, width: 14, height: 10, fill: '#f0c85a', ...edge }, g);
      el('polyline', { points: '-6,-4 0,1 6,-4', fill: 'none', stroke: OUTLINE, 'stroke-width': 1 }, g);
      el('animateMotion', { dur: `${dur}s`, repeatCount: 'indefinite', path: d, calcMode: 'linear' }, g);
    };
    letter('M65 57 L220 57 L375 57 L220 57 L65 57', 7);
    letter('M65 196 L220 196 L375 196 L375 272 L220 272 L65 272', 9);
  } else svg.classList.add('rz-still');
}

function initGlossary(): void {
  const dl = document.getElementById('rz-gloss');
  if (!dl) return;
  for (const g of GLOSSARY) {
    html('dt', undefined, g.term, dl);
    html('dd', undefined, g.plain, dl);
  }
}

export function initResilience(): void {
  const motion = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  initQueue(motion);
  initStairs(motion);
  initBars();
  initTimeline(motion);
  initGlossary();
}

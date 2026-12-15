// 도트풍 아이소메트릭 도해(SVG). 외부 이미지 없이 코드로 그린다.
// 좌표는 모두 2px 단위로 맞추고 crispEdges로 그려 도트처럼 보이게 한다.
import { BLOCKS, LINKS, ZONES, type Block, type Palette, type Step } from './data';

const NS = 'http://www.w3.org/2000/svg';
const DX = 28; // 격자 1칸의 화면 x 크기(반)
const DY = 14; // 격자 1칸의 화면 y 크기(반)
export const OUTLINE = '#0a0d13';
const WARN = '#ff6b6b';

/** [윗면, 왼쪽면, 오른쪽면] */
export const PALETTE: Record<Palette, [string, string, string]> = {
  blue: ['#8cc2ff', '#4f87d1', '#3a63a3'],
  orange: ['#ffbc73', '#e0823a', '#b0602a'],
  pink: ['#ff9ccf', '#d9609f', '#a84a7e'],
  red: ['#ff8a80', '#d65a52', '#a3423d'],
  teal: ['#7fe3d6', '#3fb0a4', '#2e867d'],
  violet: ['#b7a6ff', '#8670d6', '#6451a8'],
  yellow: ['#ffd966', '#e0a82e', '#b0801f'],
  gray: ['#b4b8c8', '#7e8398', '#5d6176'],
};
const ZONE_TINT: Record<Palette, string> = {
  blue: '#6cb6ff',
  orange: '#ff9b4a',
  pink: '#ff7ab8',
  red: '#ff8a80',
  teal: '#5fd6c8',
  violet: '#a28bff',
  yellow: '#ffd24a',
  gray: '#9aa0b8',
};

const even = (n: number) => Math.round(n / 2) * 2;
export const project = (gx: number, gy: number, z = 0): [number, number] => [even((gx - gy) * DX), even((gx + gy) * DY - z)];

function el<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number> = {}, parent?: Element): SVGElementTagNameMap[K] {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  parent?.appendChild(node);
  return node;
}

const pts = (list: Array<[number, number]>) => list.map(([x, y]) => `${x},${y}`).join(' ');

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export class Diagram {
  readonly svg: SVGSVGElement;
  private blockEls = new Map<string, SVGGElement>();
  private linkEls = new Map<string, SVGPathElement>();
  private linkPaths = new Map<string, Array<[number, number]>>();
  private dotLayer: SVGGElement;
  private full: Box;
  private blockBox = new Map<string, Box>();

  constructor(private motion: boolean) {
    this.svg = el('svg', { role: 'img', 'aria-label': '서비스 구성도: 내 기기, Cloudflare, Mac mini, 기상청, Windows PC, 모니터링', 'shape-rendering': 'crispEdges' });
    this.svg.classList.add('iso');
    const defs = el('defs', {}, this.svg);
    const pat = el('pattern', { id: 'dither', width: 4, height: 4, patternUnits: 'userSpaceOnUse' }, defs);
    el('rect', { x: 0, y: 0, width: 2, height: 2, fill: '#000', opacity: 0.1 }, pat);
    el('rect', { x: 2, y: 2, width: 2, height: 2, fill: '#000', opacity: 0.1 }, pat);

    const zoneLayer = el('g', {}, this.svg);
    const linkLayer = el('g', {}, this.svg);
    this.dotLayer = el('g', { class: 'dots' }, this.svg);
    const blockLayer = el('g', {}, this.svg);

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    const grow = (x: number, y: number) => {
      minX = Math.min(minX, x); maxX = Math.max(maxX, x);
      minY = Math.min(minY, y); maxY = Math.max(maxY, y);
    };

    for (const z of ZONES) {
      const g = el('g', { class: 'zone' }, zoneLayer);
      const a = project(z.x, z.y), b = project(z.x + z.w, z.y), c = project(z.x + z.w, z.y + z.d), d = project(z.x, z.y + z.d);
      const tint = ZONE_TINT[z.palette];
      // 판 두께(옆면)
      el('polygon', { points: pts([d, c, [c[0], c[1] + 6], [d[0], d[1] + 6]]), fill: tint, opacity: 0.22 }, g);
      el('polygon', { points: pts([b, c, [c[0], c[1] + 6], [b[0], b[1] + 6]]), fill: tint, opacity: 0.12 }, g);
      el('polygon', { points: pts([a, b, c, d]), fill: tint, 'fill-opacity': 0.08, stroke: tint, 'stroke-opacity': 0.7, 'stroke-width': 2, 'stroke-dasharray': '8 6' }, g);
      const label = el('text', { x: d[0] + 4, y: d[1] + 22, class: 'zone-label', fill: tint }, g);
      label.textContent = z.label;
      for (const p of [a, b, c, d]) grow(p[0], p[1] + 6);
      grow(d[0], d[1] + 28);
    }

    const centers = new Map<string, [number, number]>();
    for (const b of BLOCKS) centers.set(b.id, [b.x + b.w / 2, b.y + b.d / 2]);

    for (const l of LINKS) {
      const [ax, ay] = centers.get(l.from)!;
      const [bx, by] = centers.get(l.to)!;
      const grid: Array<[number, number]> = [[ax, ay], ...(l.via ?? []), [bx, by]];
      const screen = grid.map(([gx, gy]) => project(gx, gy, 2));
      this.linkPaths.set(l.id, screen);
      const path = el('path', { d: 'M' + screen.map(([x, y]) => `${x} ${y}`).join(' L'), class: 'link', 'data-id': l.id, fill: 'none' }, linkLayer);
      this.linkEls.set(l.id, path);
    }

    // 뒤(위)에 있는 블록부터 그린다(화가 알고리즘)
    const ordered = [...BLOCKS].sort((p, q) => p.x + p.w + p.y + p.d - (q.x + q.w + q.y + q.d));
    for (const b of ordered) {
      const g = this.drawBlock(b, blockLayer);
      this.blockEls.set(b.id, g);
      // 렌더 전에는 getBBox를 쓸 수 없어 좌표로 직접 계산한다
      const a = project(b.x, b.y, b.h), bC = project(b.x + b.w, b.y + b.d, 0), top = project(b.x + b.w, b.y, b.h), left = project(b.x, b.y + b.d, 0);
      const bx0 = Math.min(a[0], left[0]), bx1 = Math.max(top[0], bC[0]);
      const by0 = a[1] - 4, by1 = bC[1];
      this.blockBox.set(b.id, { x: bx0, y: by0, w: bx1 - bx0, h: by1 - by0 });
      grow(bx0, by0); grow(bx1, by1);
    }

    const pad = 24;
    this.full = { x: minX - pad, y: minY - pad - 24, w: maxX - minX + pad * 2, h: maxY - minY + pad * 2 + 24 };
    this.setView(this.full);
  }

  private drawBlock(b: Block, parent: Element): SVGGElement {
    const [topC, leftC, rightC] = PALETTE[b.palette];
    const g = el('g', { class: 'block', 'data-id': b.id }, parent);
    const A = project(b.x, b.y, b.h); // 윗면: 뒤 꼭짓점
    const B = project(b.x + b.w, b.y, b.h);
    const C = project(b.x + b.w, b.y + b.d, b.h);
    const D = project(b.x, b.y + b.d, b.h);
    const Bb = project(b.x + b.w, b.y, 0);
    const Cb = project(b.x + b.w, b.y + b.d, 0);
    const Db = project(b.x, b.y + b.d, 0);
    const edge = { stroke: OUTLINE, 'stroke-width': 2, 'stroke-linejoin': 'round' };
    el('polygon', { points: pts([D, C, Cb, Db]), fill: leftC, ...edge, class: 'face' }, g);
    el('polygon', { points: pts([D, C, Cb, Db]), fill: 'url(#dither)', stroke: 'none' }, g);
    el('polygon', { points: pts([B, C, Cb, Bb]), fill: rightC, ...edge, class: 'face' }, g);
    el('polygon', { points: pts([B, C, Cb, Bb]), fill: 'url(#dither)', stroke: 'none' }, g);
    el('polygon', { points: pts([A, B, C, D]), fill: topC, ...edge, class: 'face top' }, g);
    // 윗면 안쪽 하이라이트 선
    el('polyline', { points: pts([[D[0] + 4, D[1]], [A[0], A[1] + 2], [B[0] - 4, B[1]]]), fill: 'none', stroke: '#eef1f7', 'stroke-opacity': 0.45, 'stroke-width': 2 }, g);
    const cx = even((A[0] + C[0]) / 2), cy = even((A[1] + C[1]) / 2);
    const t = el('text', { x: cx, y: cy + 4, class: 'block-label', 'text-anchor': 'middle' }, g);
    t.textContent = b.label;
    return g;
  }

  setView(box: Box): void {
    this.svg.setAttribute('viewBox', `${box.x} ${box.y} ${box.w} ${box.h}`);
  }

  /** 좁은 화면에서 현재 단계의 블록 주변으로 확대한다. 넓은 화면은 전체. */
  fit(step: Step | null, narrow: boolean): void {
    if (!narrow || !step) {
      this.setView(this.full);
      return;
    }
    const ids = [...step.blocks, ...(step.warn ?? [])];
    for (const sl of step.links) {
      const l = LINKS.find((x) => x.id === sl.id);
      if (l) ids.push(l.from, l.to);
    }
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const id of ids) {
      const bb = this.blockBox.get(id);
      if (!bb) continue;
      x0 = Math.min(x0, bb.x); y0 = Math.min(y0, bb.y);
      x1 = Math.max(x1, bb.x + bb.w); y1 = Math.max(y1, bb.y + bb.h);
    }
    if (!isFinite(x0)) {
      this.setView(this.full);
      return;
    }
    const minW = 440;
    const ratio = this.full.w / this.full.h;
    let w = Math.max(x1 - x0 + 80, minW);
    let h = Math.max(y1 - y0 + 80, w / ratio);
    w = Math.max(w, h * ratio);
    h = w / ratio;
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    let vx = cx - w / 2, vy = cy - h / 2;
    vx = Math.min(Math.max(vx, this.full.x), this.full.x + this.full.w - w);
    vy = Math.min(Math.max(vy, this.full.y), this.full.y + this.full.h - h);
    if (w >= this.full.w) { w = this.full.w; vx = this.full.x; }
    if (h >= this.full.h) { h = this.full.h; vy = this.full.y; }
    this.setView({ x: Math.round(vx), y: Math.round(vy), w: Math.round(w), h: Math.round(h) });
  }

  /** 단계에 맞춰 블록·연결선을 강조하고 데이터 점을 다시 만든다. */
  show(step: Step | null): void {
    this.svg.classList.toggle('has-step', step !== null);
    const on = new Set(step?.blocks ?? []);
    const warn = new Set(step?.warn ?? []);
    for (const [id, g] of this.blockEls) {
      g.classList.toggle('on', on.has(id));
      g.classList.toggle('warn', warn.has(id));
      g.classList.toggle('dim', step !== null && !on.has(id) && !warn.has(id));
      g.querySelectorAll<SVGElement>('.face').forEach((f) => {
        f.setAttribute('stroke', warn.has(id) ? WARN : on.has(id) ? '#f0c85a' : OUTLINE);
      });
    }
    const active = new Map((step?.links ?? []).map((l) => [l.id, l]));
    for (const [id, path] of this.linkEls) {
      path.classList.toggle('on', active.has(id));
      path.classList.toggle('dim', step !== null && !active.has(id));
    }
    this.dotLayer.replaceChildren();
    if (!this.motion) return;
    for (const [id, pts2] of this.linkPaths) {
      const sl = active.get(id);
      const list = sl?.rev ? [...pts2].reverse() : pts2;
      const d = 'M' + list.map(([x, y]) => `${x} ${y}`).join(' L');
      const n = sl ? 3 : 1;
      for (let i = 0; i < n; i++) {
        const dot = el('rect', { width: sl ? 6 : 4, height: sl ? 6 : 4, x: sl ? -3 : -2, y: sl ? -3 : -2, class: sl ? 'dot on' : 'dot' }, this.dotLayer);
        el('animateMotion', { dur: sl ? '1.6s' : '4s', repeatCount: 'indefinite', path: d, begin: `${-(i * 1.6) / n}s`, calcMode: 'linear' }, dot);
      }
    }
  }
}

// 넓은 화면의 사이드 내비게이션(엘리베이터 층 버튼 패널)과 좁은 화면의 '↑ 위로' 버튼. 보이는 쪽은 about.css가 정한다.
import { GROUND_NAV, LOBBY_NAV, ROOMS } from './engineData';

export function initSideNav(): void {
  const nav = document.getElementById('sidenav');
  if (!nav) return;
  const targets: Array<{ el: Element; link: HTMLAnchorElement }> = [];
  const add = (parent: Element, id: string, title: string, floor: string | null, depth: number, targetId = id): void => {
    const a = document.createElement('a');
    a.className = floor ? 'sn-item deep' : 'sn-item';
    a.href = `#${targetId}`;
    a.style.setProperty('--d', String(depth));
    if (floor) {
      const f = document.createElement('span');
      f.className = 'floor';
      f.textContent = floor;
      a.appendChild(f);
    }
    const t = document.createElement('span');
    t.className = 'sn-t';
    t.textContent = title;
    a.appendChild(t);
    parent.appendChild(a);
    const target = document.getElementById(id);
    const el = id.startsWith('h-') ? target?.closest('section') : target;
    if (el) targets.push({ el, link: a });
  };
  const mk = (cls: string, text?: string) => {
    const n = document.createElement('div');
    n.className = cls;
    if (text) n.textContent = text;
    nav.appendChild(n);
    return n;
  };
  mk('sn-head', '지상');
  for (const g of GROUND_NAV) add(nav, g.id, g.title, null, 0);
  const gap = mk('sn-gap');
  gap.appendChild(document.createElement('span')).textContent = '▼ 맨홀';
  add(nav, LOBBY_NAV.id, LOBBY_NAV.title, null, 0);
  mk('sn-head', '지하');
  ROOMS.forEach((r, i) => add(nav, r.id, r.title, r.floor, i + 1));

  // 읽는 줄(화면 위에서 35%)을 지난 섹션 중 가장 아래 것이 현재 위치다. 섹션이 그 줄에 걸치거나 벗어날 때마다 다시 계산한다.
  let current: HTMLAnchorElement | undefined;
  const update = (): void => {
    const line = window.innerHeight * 0.35;
    const hit = [...targets].reverse().find((t) => t.el.getBoundingClientRect().top <= line);
    if (!hit || hit.link === current) return;
    current?.removeAttribute('aria-current');
    hit.link.setAttribute('aria-current', 'true');
    current = hit.link;
    if (nav.scrollHeight > nav.clientHeight) hit.link.scrollIntoView({ block: 'nearest' });
  };
  const io = new IntersectionObserver(update, { rootMargin: '-35% 0px -64% 0px' });
  for (const t of targets) io.observe(t.el);
  update();

  // 좁은 화면: 위로 스크롤하는 동안만 잠깐 보이는 '↑ 위로'
  const top = document.getElementById('to-top') as HTMLButtonElement | null;
  if (!top) return;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let lastY = window.scrollY;
  let hideTimer: number | undefined;
  window.addEventListener(
    'scroll',
    () => {
      const y = window.scrollY;
      const up = y < lastY - 4 && y > 800;
      lastY = y;
      if (!up) return;
      top.hidden = false;
      window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(() => (top.hidden = true), 2500);
    },
    { passive: true },
  );
  top.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' });
    top.hidden = true;
  });
}

import './about.css';
import '../ui/cursor.css';
import { DECISIONS, SCENARIOS, TECH } from './data';
import { Diagram } from './diagram';
import { initResilience } from './resilienceView';
import { initLab } from './labView';
import { initEngine } from './engineView';
import { initSideNav } from './sideNav';

const STEP_MS = 4000;
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const narrowQuery = window.matchMedia('(max-width: 640px)');

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const tabsEl = $('tabs');
const stepsEl = $('steps');
const cardEl = $('card');
const playBtn = $<HTMLButtonElement>('play');
const counterEl = $('counter');

const diagram = new Diagram(!reduced);
$('diagram').appendChild(diagram.svg);

let scenarioIdx = 0;
let stepIdx = 0;
let playing = !reduced; // 움직임 줄이기 설정이면 자동 재생하지 않는다
let timer: number | undefined;

function scenario() {
  return SCENARIOS[scenarioIdx]!;
}

function renderTabs(): void {
  tabsEl.replaceChildren(
    ...SCENARIOS.map((s, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'tab';
      b.role = 'tab';
      b.id = `tab-${s.id}`;
      b.textContent = s.title;
      b.setAttribute('aria-selected', String(i === scenarioIdx));
      b.tabIndex = i === scenarioIdx ? 0 : -1;
      b.addEventListener('click', () => selectScenario(i));
      b.addEventListener('keydown', (e) => {
        if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
        e.preventDefault();
        e.stopPropagation();
        const n = (scenarioIdx + (e.key === 'ArrowRight' ? 1 : SCENARIOS.length - 1)) % SCENARIOS.length;
        selectScenario(n);
        document.getElementById(`tab-${SCENARIOS[n]!.id}`)?.focus();
      });
      return b;
    }),
  );
}

function renderSteps(): void {
  stepsEl.replaceChildren(
    ...scenario().steps.map((s, i) => {
      const li = document.createElement('li');
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'step';
      const num = document.createElement('span');
      num.className = 'num';
      num.textContent = String(i + 1);
      const text = document.createElement('span');
      text.textContent = s.text;
      b.append(num, text);
      b.addEventListener('click', () => goTo(i));
      li.appendChild(b);
      return li;
    }),
  );
}

function renderStep(): void {
  const s = scenario();
  const step = s.steps[stepIdx]!;
  stepsEl.querySelectorAll('.step').forEach((b, i) => {
    const on = i === stepIdx;
    b.classList.toggle('active', on);
    if (on) b.setAttribute('aria-current', 'step');
    else b.removeAttribute('aria-current');
  });
  cardEl.replaceChildren();
  const h = document.createElement('h3');
  h.textContent = step.card.title;
  const ul = document.createElement('ul');
  for (const line of step.card.lines) {
    const li = document.createElement('li');
    li.textContent = line;
    ul.appendChild(li);
  }
  cardEl.append(h, ul);
  counterEl.textContent = `${stepIdx + 1} / ${s.steps.length}`;
  diagram.show(step);
  diagram.fit(step, narrowQuery.matches);
  const active = stepsEl.querySelectorAll('.step')[stepIdx] as HTMLElement | undefined;
  // 목록 안에서만 스크롤(페이지 전체가 끌려 내려가지 않게)
  if (active && stepsEl.scrollHeight > stepsEl.clientHeight + 2) {
    stepsEl.scrollTo({ top: active.offsetTop - stepsEl.offsetTop - 8, behavior: reduced ? 'auto' : 'smooth' });
  }
}

function schedule(): void {
  window.clearTimeout(timer);
  if (!playing || document.hidden) return;
  timer = window.setTimeout(() => goTo((stepIdx + 1) % scenario().steps.length), STEP_MS);
}

function goTo(i: number): void {
  const n = scenario().steps.length;
  stepIdx = ((i % n) + n) % n;
  renderStep();
  schedule();
}

function selectScenario(i: number): void {
  scenarioIdx = i;
  stepIdx = 0;
  renderTabs();
  renderSteps();
  renderStep();
  schedule();
}

function setPlaying(p: boolean): void {
  playing = p;
  playBtn.textContent = p ? '일시 정지' : '자동 재생';
  playBtn.setAttribute('aria-pressed', String(!p));
  schedule();
}

$('prev').addEventListener('click', () => goTo(stepIdx - 1));
$('next').addEventListener('click', () => goTo(stepIdx + 1));
playBtn.addEventListener('click', () => setPlaying(!playing));
document.addEventListener('visibilitychange', schedule);
narrowQuery.addEventListener('change', () => diagram.fit(scenario().steps[stepIdx]!, narrowQuery.matches));

// 키보드: ← → 로 이전/다음(입력·탭 목록에서는 제외)
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
  const t = e.target as HTMLElement | null;
  if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
  e.preventDefault();
  goTo(stepIdx + (e.key === 'ArrowRight' ? 1 : -1));
});

const stackEl = $('stack');
for (const row of TECH) {
  const tr = document.createElement('tr');
  const th = document.createElement('th');
  th.scope = 'row';
  th.textContent = row.area;
  const td = document.createElement('td');
  td.textContent = row.stack;
  tr.append(th, td);
  stackEl.appendChild(tr);
}
const adrEl = $('adr');
for (const d of DECISIONS) {
  const li = document.createElement('li');
  const tag = document.createElement('span');
  tag.className = 'adr-id';
  tag.textContent = d.adr;
  const b = document.createElement('strong');
  b.textContent = d.title;
  const why = document.createElement('span');
  why.className = 'why';
  why.textContent = d.why;
  li.append(tag, b, why);
  adrEl.appendChild(li);
}

setPlaying(playing);
selectScenario(0);
initResilience();
initLab();
initEngine();
initSideNav();

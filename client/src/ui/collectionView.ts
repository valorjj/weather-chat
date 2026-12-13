/** 수집첩 화면(꾸미기 창 '수집첩' 탭)과 선물 상자 DOM (ADR-165 C-6·C-7, ADR-167). 규칙은 collectionModel.ts. */
import { ApiError } from '../net/api';
import { getCollection, getMyCode, newMyCode, redeemTransferCode } from '../net/collection';
import { placeholderPixels, trinketUrl, TRINKET_SIZE, type PlaceholderPixels } from '../game/trinkets';
import type { CollectionResponse, RewardInfo, TrinketInfo } from '../protocol';
import {
  GIFT_POP_MS, PAGE_SIZE, buildCells, cellDetail, cleanCodeInput, codeDisplay, countLabel, giftNext, giftText, newCodeErrorText, NEW_CODE_WARN,
  nextCarried, pageCount, pageSlice, transferErrorText, type GiftPhase,
} from './collectionModel';
import { el } from './dom';

function pixelsToDataUrl(px: PlaceholderPixels): string {
  const c = document.createElement('canvas');
  c.width = c.height = TRINKET_SIZE;
  const ctx = c.getContext('2d');
  if (!ctx) return '';
  px.forEach((row, y) => row.forEach((color, x) => { if (color) { ctx.fillStyle = color; ctx.fillRect(x, y, 1, 1); } }));
  return c.toDataURL();
}

/** 소품 그림: 본 그림 파일이 있으면 그것, 없으면(로드 실패) 코드로 그린 임시 그림 */
export function trinketIcon(key: string, extra = ''): HTMLImageElement {
  const img = el('img', { class: `tc-icon ${extra}`.trim(), attrs: { alt: '', width: '16', height: '16', 'aria-hidden': 'true', draggable: 'false', src: trinketUrl(key) } });
  img.addEventListener('error', () => { img.src = pixelsToDataUrl(placeholderPixels(key)); }, { once: true });
  return img;
}

// ---- 선물 상자(코드로 그린 도트) ----
const GIFT_COLORS: Record<string, string> = { o: '#0a0d13', p: '#ff8fb3', d: '#d9608a', y: '#ffd84d', Y: '#c9962a', k: '#3a2a3f' };

function giftGrid(open: boolean): PlaceholderPixels {
  const g: PlaceholderPixels = Array.from({ length: TRINKET_SIZE }, () => Array<string | null>(TRINKET_SIZE).fill(null));
  const rect = (x: number, y: number, w: number, h: number, c: string): void => {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) g[j]![i] = GIFT_COLORS[c]!;
  };
  // 몸통
  rect(2, 8, 12, 7, 'o'); rect(3, 9, 10, 5, 'p'); rect(3, 12, 10, 2, 'd');
  rect(7, 9, 2, 5, 'y');
  if (open) {
    rect(3, 9, 10, 2, 'k'); rect(7, 9, 2, 2, 'k'); // 열린 입구(어둡게)
    rect(1, 2, 12, 3, 'o'); rect(2, 3, 10, 1, 'p'); rect(6, 2, 2, 3, 'y'); // 젖혀진 뚜껑
  } else {
    rect(1, 5, 14, 4, 'o'); rect(2, 6, 12, 2, 'p'); rect(7, 5, 2, 4, 'y'); // 뚜껑
    rect(4, 2, 3, 3, 'o'); rect(9, 2, 3, 3, 'o'); rect(5, 3, 1, 1, 'y'); rect(10, 3, 1, 1, 'y'); rect(7, 4, 2, 1, 'Y'); // 리본 매듭
  }
  return g;
}

export const giftDataUrl = (open: boolean): string => pixelsToDataUrl(giftGrid(open));

export interface GiftHooks {
  canCarry(): boolean;
  isCarried(key: string): boolean;
  carry(key: string): void;
  openCollection(): void;
}

/** 제보 결과 창 안에 붙는 선물 영역: 흔들리는 상자 → 누르면 '펑' → 소품·이름·설명·NEW!·들고 다니기·수집첩 보기 */
export function giftView(reward: RewardInfo, hooks: GiftHooks): HTMLElement {
  const text = giftText(reward);
  const root = el('div', { class: 'gift', attrs: { 'aria-live': 'polite' } });
  const collectionBtn = (): HTMLButtonElement => {
    const b = el('button', { class: 'px-btn', text: '수집첩 보기', attrs: { type: 'button' } });
    b.addEventListener('click', () => hooks.openCollection());
    return b;
  };
  if (reward.status === 'daily_done') {
    root.append(el('p', { class: 'gift-done', text: text.headline }), ...(hooks.canCarry() ? [el('div', { class: 'row end' }, [collectionBtn()])] : []));
    return root;
  }
  const granted = reward;
  let phase: GiftPhase = 'closed';
  const boxImg = el('img', { attrs: { src: giftDataUrl(false), alt: '', width: '16', height: '16', draggable: 'false' } });
  const box = el('button', { class: 'gift-box shake', attrs: { type: 'button', 'aria-label': '선물 상자 열기' } }, [boxImg]);
  const hint = el('p', { class: 'gift-hint', text: '선물이 도착했어요! 눌러서 열어 보세요' });
  root.append(box, hint);
  box.addEventListener('click', () => {
    phase = giftNext(phase, 'press');
    if (phase !== 'opening') return;
    box.classList.remove('shake');
    box.classList.add('pop');
    boxImg.src = giftDataUrl(true); // 뚜껑이 열린 그림
    hint.textContent = '펑!';
    window.setTimeout(() => { phase = giftNext(phase, 'done'); reveal(); }, GIFT_POP_MS);
  });
  function reveal(): void {
    const t: TrinketInfo = granted.trinket;
    const carryBtn = el('button', { class: 'px-btn px-yellow', text: hooks.isCarried(t.key) ? '들고 있어요' : '들고 다니기', attrs: { type: 'button' } });
    carryBtn.disabled = hooks.isCarried(t.key);
    carryBtn.addEventListener('click', () => { hooks.carry(t.key); carryBtn.textContent = '들고 있어요'; carryBtn.disabled = true; });
    const icon = trinketIcon(t.key, 'big');
    root.replaceChildren(
      el('div', { class: 'gift-open' }, [
        el('span', { class: 'gift-icon' }, [icon, ...(text.badge ? [el('span', { class: 'gift-new', text: text.badge })] : [])]),
        el('div', { class: 'gift-info' }, [
          el('p', { class: 'gift-name', text: t.name }),
          el('p', { class: 'gift-desc', text: t.desc }),
          el('p', { class: 'gift-today', text: text.today }),
        ]),
      ]),
      hooks.canCarry()
        ? el('div', { class: 'row end gift-actions' }, [carryBtn, collectionBtn()])
        : el('p', { class: 'gift-hint', text: '초대 방에서는 소품이 보이지 않아요' }),
    );
    carryBtn.focus({ preventScroll: true });
  }
  window.setTimeout(() => box.focus({ preventScroll: true }), 0); // 창이 붙은 뒤에
  return root;
}

// ---- 수집첩 탭 ----
export interface CollectionHooks {
  canCarry(): boolean;
  carried(): string | null;
  setCarried(key: string | null): void;
}

/** 꾸미기 창 본문 자리에 수집첩을 그린다. 서버에서 내용을 받아 오는 동안은 '불러오는 중' */
export function mountCollection(container: HTMLElement, hooks: CollectionHooks): () => void {
  let dead = false;
  let data: CollectionResponse | null = null;
  let selected: string | null = null;
  let page = 0;
  let myCode: string | null = null;
  let codeShown = false;
  let confirmNew = false;
  let notice = '';

  async function load(): Promise<void> {
    container.replaceChildren(el('p', { class: 'muted', text: '수집첩을 불러오는 중…' }));
    try {
      data = await getCollection();
      if (dead) return;
      const c = hooks.carried();
      myCode = data.owned_count > 0 ? await getMyCode().catch(() => null) : null;
      if (dead) return;
      if (c && !data.owned[c]) hooks.setCarried(null); // 옮겨 오거나 서버가 초기화돼 없는 소품이면 내려놓는다
    } catch {
      if (dead) return;
      container.replaceChildren(el('p', { class: 'form-error', text: '수집첩을 불러오지 못했어요. 잠시 뒤 다시 열어 주세요.' }));
      return;
    }
    render();
  }

  function render(): void {
    if (!data || dead) return;
    const d = data;
    const cells = buildCells(d, hooks.carried());
    const pages = pageCount(cells.length);
    page = Math.min(page, pages - 1);
    const grid = el('div', { class: 'tc-grid', attrs: { role: 'group', 'aria-label': `소품 ${PAGE_SIZE}칸` } }, pageSlice(cells, page).map((cell) => {
      const b = el('button', {
        class: `tc-cell${cell.owned ? '' : ' empty'}${cell.carried ? ' on' : ''}${selected === cell.key ? ' sel' : ''}`,
        attrs: { type: 'button', 'aria-pressed': String(selected === cell.key), 'aria-label': cell.owned ? `${cell.name}${cell.carried ? ', 들고 있음' : ''}` : '아직 못 받은 소품' },
      }, [
        el('span', { class: 'tc-thumb' }, [trinketIcon(cell.key, cell.owned ? '' : 'sil')]),
        el('span', { class: 'tc-name', text: cell.name }),
        ...(cell.carried ? [el('span', { class: 'tc-held', text: '든 중', attrs: { 'aria-hidden': 'true' } })] : []),
      ]);
      b.addEventListener('click', () => { selected = cell.key; render(); });
      return b;
    }));
    const mkPage = (label: string, aria: string, to: number): HTMLButtonElement => {
      const b = el('button', { class: 'px-btn tc-pg', text: label, attrs: { type: 'button', 'aria-label': aria } });
      b.disabled = to < 0 || to >= pages;
      b.addEventListener('click', () => { page = to; render(); });
      return b;
    };
    const pager = el('div', { class: 'tc-pager' }, [
      mkPage('◀', '이전 쪽', page - 1),
      el('span', { class: 'tc-pageno', text: `${page + 1}/${pages}`, attrs: { 'aria-live': 'polite' } }),
      mkPage('▶', '다음 쪽', page + 1),
    ]);
    const cell = cells.find((c) => c.key === selected) ?? null;
    const info = d.catalog.find((t) => t.key === selected);
    const det = cellDetail(cell, info, hooks.canCarry());
    const action = det.action
      ? el('button', { class: 'px-btn px-yellow', text: det.actionLabel, attrs: { type: 'button' } })
      : null;
    action?.addEventListener('click', () => { hooks.setCarried(nextCarried(hooks.carried(), selected!)); render(); });
    const detail = el('div', { class: 'tc-detail' }, [
      el('div', { class: 'tc-detail-text' }, [el('p', { class: 'tc-dname', text: det.title }), el('p', { class: 'tc-ddesc', text: det.desc })]),
      ...(action ? [action] : []),
    ]);

    // 내 코드: 항상 보이되 처음엔 ••••로 가린다. 보기·복사·새 코드 받기
    const codeVal = el('p', { class: 'tc-code-val', text: codeDisplay(myCode, codeShown), attrs: { 'aria-label': codeShown && myCode ? `내 코드 ${myCode}` : '내 코드(가려짐)' } });
    const codeNote = el('p', { class: 'tc-code-sub', text: notice || '새 기기에서 이 코드를 넣으면 수집첩을 이어 써요', attrs: { role: 'status' } });
    const codeBox = el('div', { class: 'tc-code' }, [codeVal, codeNote]);
    const showBtn = el('button', { class: 'px-btn', text: codeShown ? '숨기기' : '보기', attrs: { type: 'button', 'aria-pressed': String(codeShown) } });
    const copyBtn = el('button', { class: 'px-btn', text: '복사', attrs: { type: 'button' } });
    const newBtn = el('button', { class: 'px-btn', text: confirmNew ? '정말 새로 받기' : '새 코드 받기', attrs: { type: 'button' } });
    showBtn.disabled = copyBtn.disabled = newBtn.disabled = !myCode;
    showBtn.addEventListener('click', () => { codeShown = !codeShown; notice = ''; render(); });
    copyBtn.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(myCode!); notice = '복사했어요'; } catch { notice = '복사하지 못했어요. 보기를 눌러 직접 적어 주세요.'; }
      render();
    });
    newBtn.addEventListener('click', async () => {
      if (!confirmNew) { confirmNew = true; notice = NEW_CODE_WARN; render(); return; }
      newBtn.disabled = true;
      try { myCode = await newMyCode(); codeShown = true; notice = '새 코드를 받았어요. 옛 코드는 이제 쓸 수 없어요.'; } catch (e) { notice = newCodeErrorText(e instanceof ApiError ? e.status : 0); }
      confirmNew = false;
      render();
    });
    const input = el('input', { class: 'field tc-input', attrs: { type: 'text', placeholder: '받은 코드 넣기', autocomplete: 'off', autocapitalize: 'characters', spellcheck: 'false', maxlength: '40', 'aria-label': '옮기기 코드' } });
    const loadBtn = el('button', { class: 'px-btn', text: '불러오기', attrs: { type: 'button' } });
    const msg = el('p', { class: 'form-error tc-msg', text: '', attrs: { role: 'alert' } });
    loadBtn.addEventListener('click', async () => {
      const code = cleanCodeInput(input.value);
      if (!code) { msg.textContent = '코드를 넣어 주세요.'; return; }
      loadBtn.disabled = true;
      try {
        await redeemTransferCode(code);
        selected = null; notice = '';
        await load();
      } catch (e) {
        loadBtn.disabled = false;
        msg.textContent = transferErrorText(e instanceof ApiError ? e.status : 0, e instanceof ApiError ? e.retryAfterSeconds : null);
      }
    });
    input.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); loadBtn.click(); } });

    container.replaceChildren(
      el('div', { class: 'tc-head' }, [
        el('span', { class: 'tc-count', text: `수집첩 ${countLabel(d)}` }),
        el('span', { class: 'tc-today', text: `오늘 선물 ${Math.min(d.granted_today, d.daily_limit)}/${d.daily_limit}` }),
      ]),
      grid,
      ...(pages > 1 ? [pager] : []),
      detail,
      el('p', { class: 'look-label', text: '내 코드 · 다른 기기로 옮기기' }),
      el('div', { class: 'tc-transfer' }, [
        el('div', { class: 'tc-col' }, [codeBox, el('div', { class: 'tc-row even' }, [showBtn, copyBtn, newBtn])]),
        el('div', { class: 'tc-col' }, [el('div', { class: 'tc-row' }, [input, loadBtn]), msg]),
      ]),
    );
  }

  void load();
  return () => { dead = true; };
}

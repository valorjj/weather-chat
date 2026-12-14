import { CHARACTER_KINDS, CHARACTER_VARIANTS, WARDROBE_PARTS, type CharacterKind } from '../assets/manifest';
import { DEFAULT_NAME, NO_OUTFIT, PART_NAME, itemsFor, sanitizeOutfit, type WardrobePart } from '../game/wardrobe';
import type { Outfit } from '../protocol';
import { byId, el, modalClosed, modalOpened } from './dom';
import { colorSwatchOutfit, lookBackground } from './lookStack';
import { mountCollection, type CollectionHooks } from './collectionView';
import { modalIcon } from './modalIcons';

const KIND_NAME: Record<CharacterKind, string> = { m: '남자', f: '여자' };

export interface AppearanceState {
  kind: CharacterKind;
  /** 머리색 0~7 (옷은 종류마다 고정 색, ADR-073) */
  color: number;
  outfit: Outfit;
}

export interface AppearanceModal {
  close(): void;
}

let current: AppearanceModal | null = null;

export function isAppearanceModalOpen(): boolean {
  return current !== null;
}

function sprite(kind: CharacterKind, color: number, outfit: Outfit, extra = ''): HTMLElement {
  const s = el('span', { class: `char-sprite ${extra}`.trim(), attrs: { 'aria-hidden': 'true' } });
  s.style.backgroundImage = lookBackground(kind, color, outfit);
  return s;
}

/**
 * 꾸미기 창(ADR-047·073): 성별·머리색(8종)과 부위별 옷(상의·하의·모자·가방)을 고른다. 칸을 누르면 바로
 * onChange(새 상태)를 부르고 창은 열어 둔다(닫기·Esc·바깥 클릭으로 닫는다). 칸 그림은 실제 시트의 정면 대기 프레임에
 * 그 옷을 얹은 모습, 위쪽 큰 미리보기는 지금 고른 조합 전체다. `recommended`에 든 옷 키에는 '오늘 추천' 배지가 붙고, 겨울 한정 옷에는 '겨울 한정' 배지가 붙는다(기간 밖에는 목록에서 빠진다, T62).
 */
export function openAppearanceModal(
  initial: AppearanceState,
  recommended: ReadonlySet<string>,
  onChange: (state: AppearanceState) => void,
  /** 수집첩 탭(ADR-167). 없으면 탭 없이 옛 모습 그대로 */
  collection?: { hooks: CollectionHooks; startTab?: 'look' | 'collection' },
): AppearanceModal {
  current?.close();
  const root = byId('modal-root');
  const state: AppearanceState = { kind: initial.kind, color: initial.color, outfit: sanitizeOutfit(initial.outfit, initial.kind) };
  let part: WardrobePart = 'top';
  let tab: 'look' | 'collection' = collection?.startTab ?? 'look';
  let disposeCollection: (() => void) | null = null;

  const commit = (focus: string): void => {
    onChange({ kind: state.kind, color: state.color, outfit: { ...state.outfit } });
    render(focus);
  };

  const body = el('div', { class: 'look-body' });
  const closeBtn = el('button', { class: 'px-btn', text: '닫기', attrs: { type: 'button' } });
  const intro = el('p', { class: 'muted', text: '성별·머리색, 머리 모양과 옷을 골라 보세요. 누르면 바로 적용되고 모두에게 보여요.' });
  const topTabs = (['look', 'collection'] as const).map((t) => {
    const b = el('button', { class: 'wd-tab', text: t === 'look' ? '모습' : '수집첩', attrs: { type: 'button', role: 'tab', 'data-top': t } });
    b.addEventListener('click', () => { tab = t; render(''); });
    return b;
  });
  const tabBar = collection ? el('div', { class: 'wd-tabs look-tabs', attrs: { role: 'tablist', 'aria-label': '꾸미기 구분' } }, topTabs) : null;
  const dialog = el('div', { class: 'modal wide m-look', attrs: { role: 'dialog', 'aria-label': '꾸미기' } }, [
    el('h2', {}, [modalIcon('look'), '꾸미기']),
    ...(tabBar ? [tabBar] : []),
    intro,
    body,
    el('div', { class: 'modal-actions' }, [closeBtn]),
  ]);
  const backdrop = el('div', { class: 'backdrop' }, [dialog]);

  const section = (title: string): HTMLElement => el('p', { class: 'look-label', text: title });

  function render(focus: string): void {
    disposeCollection?.();
    disposeCollection = null;
    for (const b of topTabs) b.setAttribute('aria-selected', String(b.dataset.top === tab));
    intro.hidden = tab === 'collection';
    if (tab === 'collection' && collection) {
      const wrap = el('div', { class: 'look-col tc-wrap' });
      body.replaceChildren(wrap);
      disposeCollection = mountCollection(wrap, collection.hooks);
      return;
    }
    // 1) 큰 미리보기 + 성별
    const kindBtns = CHARACTER_KINDS.map((k) => {
      const b = el('button', {
        class: 'px-btn wd-seg', text: KIND_NAME[k],
        attrs: { type: 'button', role: 'radio', 'aria-checked': String(k === state.kind), 'data-focus': `kind:${k}` },
      });
      b.addEventListener('click', () => { state.kind = k; state.outfit = sanitizeOutfit(state.outfit, k); commit(`kind:${k}`); });
      return b;
    });
    const head = el('div', { class: 'look-head' }, [
      el('div', { class: 'look-preview', attrs: { role: 'img', 'aria-label': '지금 고른 모습' } }, [sprite(state.kind, state.color, state.outfit, 'xl')]),
      el('div', { class: 'look-head-side' }, [
        section('성별'),
        el('div', { class: 'look-kinds', attrs: { role: 'radiogroup', 'aria-label': '성별' } }, kindBtns),
      ]),
    ]);

    // 2) 머리색 8종(지금 입은 옷을 얹은 모습. 모자는 머리를 가리므로 뺀다)
    const colors: HTMLButtonElement[] = [];
    for (let c = 0; c < CHARACTER_VARIANTS; c++) {
      const b = el('button', {
        class: 'char-choice small',
        attrs: {
          type: 'button', role: 'radio', 'aria-checked': String(c === state.color),
          'aria-label': `머리색 ${c + 1}번`, 'data-focus': `color:${c}`,
        },
      }, [sprite(state.kind, c, colorSwatchOutfit(state.outfit))]);
      b.addEventListener('click', () => { state.color = c; commit(`color:${c}`); });
      colors.push(b);
    }

    // 3) 부위 탭 + 옷 칸
    const tabs = WARDROBE_PARTS.map((p) => {
      const b = el('button', {
        class: 'wd-tab', text: PART_NAME[p],
        attrs: { type: 'button', role: 'tab', 'aria-selected': String(p === part), 'data-focus': `tab:${p}` },
      });
      b.addEventListener('click', () => { part = p; render(`tab:${p}`); });
      return b;
    });
    const cells: (string | null)[] = [null, ...itemsFor(part, state.kind).map((i) => i.key)];
    const itemBtns = cells.map((key) => {
      const it = key ? itemsFor(part, state.kind).find((i) => i.key === key)! : null;
      const name = it ? it.name : DEFAULT_NAME[part];
      const rec = key !== null && recommended.has(key);
      const season = it?.season === 'winter';
      const on = state.outfit[part] === key;
      const thumb = sprite(state.kind, state.color, { ...NO_OUTFIT, [part]: key });
      const b = el('button', {
        class: 'wd-item',
        attrs: {
          type: 'button', role: 'radio', 'aria-checked': String(on),
          'aria-label': `${PART_NAME[part]} ${name}${rec ? ', 오늘 추천' : ''}${season ? ', 겨울 한정' : ''}`, 'data-focus': `item:${part}:${key ?? ''}`,
        },
      }, [
        el('span', { class: 'wd-thumb' }, [thumb]),
        el('span', { class: 'wd-name', text: name }),
        ...(rec ? [el('span', { class: 'wd-rec', text: '오늘 추천', attrs: { 'aria-hidden': 'true' } })] : []),
        // 겨울 한정 배지(눈송이는 CSS 도트). 한정 옷은 '오늘 추천'에 넣지 않으므로 왼쪽 위 배지와 겹치지 않는다
        ...(season ? [el('span', { class: 'wd-season', attrs: { 'aria-hidden': 'true' } }, [el('i', { class: 'wd-flake' }), '겨울 한정'])] : []),
      ]);
      b.addEventListener('click', () => { state.outfit = { ...state.outfit, [part]: key }; commit(`item:${part}:${key ?? ''}`); });
      return b;
    });

    // 넓은 화면(960px 이상)에서는 왼쪽(미리보기·성별·머리색)과 오른쪽(옷) 두 단, 좁은 화면에서는 위아래로 쌓는다
    body.replaceChildren(
      el('div', { class: 'look-col' }, [
        head,
        section('머리색'),
        el('div', { class: 'look-grid', attrs: { role: 'radiogroup', 'aria-label': '머리색 선택' } }, colors),
      ]),
      el('div', { class: 'look-col' }, [
        section('머리 모양·옷'),
        el('div', { class: 'wd-tabs', attrs: { role: 'tablist', 'aria-label': '머리·옷 부위' } }, tabs),
        el('div', { class: 'wd-grid', attrs: { role: 'radiogroup', 'aria-label': `${PART_NAME[part]} 고르기` } }, itemBtns),
      ]),
    );
    for (const target of body.querySelectorAll<HTMLElement>('[data-focus]')) {
      if (target.dataset.focus === focus) { target.focus(); break; }
    }
  }

  const onKey = (ev: KeyboardEvent) => {
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); modal.close(); }
  };
  let closed = false;
  const modal: AppearanceModal = {
    close() {
      if (closed) return;
      closed = true;
      disposeCollection?.();
      window.removeEventListener('keydown', onKey, true);
      backdrop.remove();
      modalClosed();
      if (current === modal) current = null;
    },
  };
  closeBtn.addEventListener('click', () => modal.close());
  backdrop.addEventListener('pointerdown', (ev) => { if (ev.target === backdrop) modal.close(); });
  window.addEventListener('keydown', onKey, true);
  root.append(backdrop);
  modalOpened();
  current = modal;
  render('tab:top');
  return modal;
}

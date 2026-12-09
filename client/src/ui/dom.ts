/** 바닐라 DOM 헬퍼. 사용자 입력은 항상 textContent로만 넣는다(XSS 방지). */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: { class?: string; text?: string; attrs?: Record<string, string> } = {},
  children: (HTMLElement | string)[] = [],
): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (props.class) e.className = props.class;
  if (props.text !== undefined) e.textContent = props.text;
  for (const [k, v] of Object.entries(props.attrs ?? {})) e.setAttribute(k, v);
  for (const c of children) e.append(c);
  return e;
}

export function byId<T extends HTMLElement = HTMLElement>(id: string): T {
  const e = document.getElementById(id);
  if (!e) throw new Error(`#${id} not found`);
  return e as T;
}

/** 터치가 주 입력인 기기인가 (안내 문구를 키보드/터치로 나누는 데 사용) */
export function isTouchPrimary(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(pointer: coarse)').matches;
}

/** 열려 있는 모달 수. 0보다 크면 게임 키 입력을 막는다. */
let openModals = 0;
export function modalOpened(): void { openModals++; }
export function modalClosed(): void { openModals = Math.max(0, openModals - 1); }
export function isModalOpen(): boolean { return openModals > 0; }

/** 포커스된 입력 종류: 채팅 입력창 / 그 밖의 입력창·텍스트 영역 / 없음 (단축키 판정용) */
export function focusKind(): 'none' | 'chat' | 'field' {
  const a = document.activeElement;
  if (a instanceof HTMLInputElement && a.id === 'chat-input') return 'chat';
  return a instanceof HTMLInputElement || a instanceof HTMLTextAreaElement ? 'field' : 'none';
}

/** 입력창에 포커스가 있는가 (게임 키 입력 차단용) */
export function isTyping(): boolean {
  const a = document.activeElement;
  return a instanceof HTMLInputElement || a instanceof HTMLTextAreaElement;
}

/**
 * 키보드 단축키 판정(순수 함수). DOM·Phaser와 분리해 테스트한다. (ADR-038)
 * 터치 기기에서는 항상 'none'이라 터치 동작은 그대로다.
 */

export interface ShortcutKey {
  key: string;
  /** 물리 키 위치(KeyF 등). 한글 자판에서도 같은 키를 알아보는 데 쓴다 */
  code?: string;
  ctrlKey: boolean;
  metaKey: boolean;
  altKey: boolean;
  /** IME 조합 중(한글 입력 등)에는 단축키를 처리하지 않는다 */
  isComposing?: boolean;
}

export type FocusKind = 'none' | 'chat' | 'field'; // 채팅 입력창 / 그 밖의 입력창·텍스트 영역
export type ModalKind = 'none' | 'report' | 'other'; // other = 입장 모달 등

export interface ShortcutContext {
  touch: boolean;
  welcomed: boolean;
  role: 'player' | 'spectator' | null;
  focus: FocusKind;
  modal: ModalKind;
}

export type ShortcutAction = 'none' | 'focus-chat' | 'open-report' | 'submit-report' | 'close-report' | 'blur-input' | 'open-forecast';

export function hasSubmitModifier(k: ShortcutKey): boolean {
  return k.metaKey || k.ctrlKey || k.altKey;
}

export function decideShortcut(k: ShortcutKey, c: ShortcutContext): ShortcutAction {
  if (c.touch || k.isComposing) return 'none';

  if (k.key === 'Escape') {
    if (c.modal === 'report') return 'close-report';
    if (c.modal === 'other') return 'none'; // 입장 모달은 Esc로 닫지 않는다
    return c.focus !== 'none' ? 'blur-input' : 'none';
  }

  if (k.key === 'Enter' && hasSubmitModifier(k)) {
    if (c.modal === 'report') return c.focus === 'field' ? 'submit-report' : 'none';
    if (c.modal === 'other' || !c.welcomed) return 'none';
    return 'open-report'; // 관람자도 제보할 수 있다
  }

  if (k.key === '/' && !hasSubmitModifier(k)) {
    if (c.modal !== 'none' || c.focus !== 'none') return 'none'; // 입력 중이면 일반 문자
    return c.welcomed && c.role === 'player' ? 'focus-chat' : 'none';
  }

  // F: 시간대별 예보 창 (ADR-053). 입력 중·모달 중에는 일반 문자
  if (!hasSubmitModifier(k) && (k.key === 'f' || k.key === 'F' || k.key === 'ㄹ' || k.code === 'KeyF')) {
    return c.modal === 'none' && c.focus === 'none' ? 'open-forecast' : 'none';
  }

  return 'none';
}

/** 제보하기 단축키 안내 문구: Mac이면 ⌘, 아니면 Ctrl */
export function reportShortcutLabel(platform: string): string {
  return /mac|iphone|ipad/i.test(platform) ? '⌘+Enter' : 'Ctrl+Enter';
}

export type MoveDir = 'up' | 'down' | 'left' | 'right';

const ARROW_DIRS: Record<string, MoveDir> = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
/** WASD: 물리 키 위치(영문·한글 자판 공통) 우선, code가 없으면 글자(w/a/s/d, 한글 ㅈ/ㅁ/ㄴ/ㅇ)로 본다 (ADR-099) */
const WASD_CODES: Record<string, MoveDir> = { KeyW: 'up', KeyA: 'left', KeyS: 'down', KeyD: 'right' };
const WASD_CHARS: Record<string, MoveDir> = {
  w: 'up', W: 'up', ㅈ: 'up', a: 'left', A: 'left', ㅁ: 'left', s: 'down', S: 'down', ㄴ: 'down', d: 'right', D: 'right', ㅇ: 'right',
};

/**
 * 이동 키 판정(순수 함수). 방향키는 기존대로 항상, WASD는 입력창·모달·IME 조합 중·수식키(Cmd+A 등)가 있으면 무시한다.
 * 방향키도 입력창 안에서는 커서 이동이므로 호출부가 inputBlocked로 먼저 거른다.
 */
export function moveKeyDir(k: ShortcutKey, c: { focus: FocusKind; modal: ModalKind }): MoveDir | null {
  const arrow = ARROW_DIRS[k.key];
  if (arrow) return arrow;
  if (k.isComposing || hasSubmitModifier(k) || c.focus !== 'none' || c.modal !== 'none') return null;
  return (k.code ? WASD_CODES[k.code] : undefined) ?? WASD_CHARS[k.key] ?? null;
}

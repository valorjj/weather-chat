/** 닉네임 기억 (ADR-022). 저장소 접근은 모두 실패해도 기존 동작(모달 표시)으로 돌아간다. */
export const SESSION_NICK_KEY = 'weather_chat_nickname';
export const LAST_NICK_KEY = 'weather_chat_last_nickname';

export const NICK_MAX = 10;

/** 서버가 붙이는 `#태그`(ADR-029)를 제거한 입력 닉네임. 서버가 돌려준 표시 이름을 다시 보내면 태그가 중복되므로 저장·전송 전에 쓴다. */
export function stripTag(name: string): string {
  const i = name.lastIndexOf('#');
  return (i >= 0 ? name.slice(0, i) : name).trim();
}

/** 입력 닉네임 검증 메시지(정상이면 null). 길이는 태그를 뺀 입력 기준 1~10자, '#' 금지 */
export function nicknameError(nick: string): string | null {
  if (nick.includes('#')) return "닉네임에 '#'은 쓸 수 없어요. 태그는 자동으로 붙어요.";
  const n = Array.from(nick).length;
  if (n < 1 || n > NICK_MAX) return '닉네임은 1~10자로 입력해 주세요.';
  return null;
}

type Store = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;

function safeGet(store: Store | undefined, key: string): string | null {
  try {
    return store?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

function safeSet(store: Store | undefined, key: string, value: string): void {
  try {
    store?.setItem(key, value);
  } catch {
    /* 무시 */
  }
}

function safeStorage(kind: 'sessionStorage' | 'localStorage'): Store | undefined {
  try {
    return globalThis[kind];
  } catch {
    return undefined;
  }
}

export interface NicknameStores {
  session?: Store;
  local?: Store;
}

function defaults(s: NicknameStores): { session: Store | undefined; local: Store | undefined } {
  return {
    session: 'session' in s ? s.session : safeStorage('sessionStorage'),
    local: 'local' in s ? s.local : safeStorage('localStorage'),
  };
}

export interface StartPlan {
  /** 모달 없이 바로 입장할 닉네임 (없으면 null) */
  autoJoin: string | null;
  /** 모달에 미리 채울 닉네임 */
  prefill: string;
}

/** 페이지 로드 시: sessionStorage에 닉네임이 있으면 자동 재입장, 없으면 마지막 닉네임으로 모달 미리 채움 */
export function planStart(stores: NicknameStores = {}): StartPlan {
  const { session, local } = defaults(stores);
  const saved = stripTag(safeGet(session, SESSION_NICK_KEY) ?? '');
  if (saved) return { autoJoin: saved, prefill: saved };
  return { autoJoin: null, prefill: stripTag(safeGet(local, LAST_NICK_KEY) ?? '') };
}

/** welcome 성공 시 두 저장소에 기록 */
export function rememberNickname(nickname: string, stores: NicknameStores = {}): void {
  const { session, local } = defaults(stores);
  const input = stripTag(nickname); // 서버가 준 표시 이름이어도 입력 닉네임만 저장
  safeSet(session, SESSION_NICK_KEY, input);
  safeSet(local, LAST_NICK_KEY, input);
}

/** 서버가 닉네임을 거부(invalid_nickname)하면 자동 재입장 값을 지운다. 마지막 닉네임은 유지(미리 채움용) */
export function forgetSessionNickname(stores: NicknameStores = {}): void {
  const { session } = defaults(stores);
  try {
    session?.removeItem(SESSION_NICK_KEY);
  } catch {
    /* 무시 */
  }
}

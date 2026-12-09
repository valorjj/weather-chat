import { DEFAULT_CHARACTER_KIND, isCharacterKind, type CharacterKind } from '../assets/manifest';

/** 마지막으로 고른 캐릭터 종류 기억 (ADR-041). 저장소 접근이 실패하면 기본값(남)으로 동작한다. */
export const CHARACTER_KIND_KEY = 'weather_chat_character';

type Store = Pick<Storage, 'getItem' | 'setItem'>;

function defaultStore(): Store | undefined {
  try {
    return globalThis.localStorage;
  } catch {
    return undefined;
  }
}

export function loadCharacterKind(store: Store | undefined = defaultStore()): CharacterKind {
  try {
    const v = store?.getItem(CHARACTER_KIND_KEY);
    return isCharacterKind(v) ? v : DEFAULT_CHARACTER_KIND;
  } catch {
    return DEFAULT_CHARACTER_KIND;
  }
}

export function saveCharacterKind(kind: CharacterKind, store: Store | undefined = defaultStore()): void {
  try {
    store?.setItem(CHARACTER_KIND_KEY, kind);
  } catch {
    /* 무시 */
  }
}

/** 마지막으로 고른 옷 색(0~7) 기억 (ADR-047). 없거나 잘못되면 null → 서버·클라이언트가 닉네임 태그로 자동 */
export const CHARACTER_COLOR_KEY = 'weather_chat_color';

export function loadCharacterColor(store: Store | undefined = defaultStore()): number | null {
  try {
    const v = store?.getItem(CHARACTER_COLOR_KEY);
    if (v == null || !/^[0-7]$/.test(v)) return null;
    return Number(v);
  } catch {
    return null;
  }
}

export function saveCharacterColor(color: number, store: Store | undefined = defaultStore()): void {
  try {
    store?.setItem(CHARACTER_COLOR_KEY, String(color));
  } catch {
    /* 무시 */
  }
}

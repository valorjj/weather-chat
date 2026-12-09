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

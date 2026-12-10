import type { CharacterKind } from '../assets/manifest';
import { NO_OUTFIT, sanitizeOutfit } from '../game/wardrobe';
import type { Outfit } from '../protocol';

/** 마지막으로 고른 옷차림 기억(ADR-073, JSON). 저장소 접근이 실패하거나 값이 손상됐으면 기본/없음으로 동작한다 */
export const OUTFIT_KEY = 'weather_chat_outfit';

type Store = Pick<Storage, 'getItem' | 'setItem'>;

function defaultStore(): Store | undefined {
  try {
    return globalThis.localStorage;
  } catch {
    return undefined;
  }
}

/** 저장된 옷차림을 그 성별에 맞게 걸러 돌려준다(없는 옷·다른 성별 옷은 null) */
export function loadOutfit(kind: CharacterKind, store: Store | undefined = defaultStore()): Outfit {
  try {
    const raw = store?.getItem(OUTFIT_KEY);
    if (!raw) return { ...NO_OUTFIT };
    return sanitizeOutfit(JSON.parse(raw), kind);
  } catch {
    return { ...NO_OUTFIT };
  }
}

export function saveOutfit(outfit: Outfit, store: Store | undefined = defaultStore()): void {
  try {
    store?.setItem(OUTFIT_KEY, JSON.stringify(outfit));
  } catch {
    /* 무시 */
  }
}

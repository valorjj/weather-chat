/**
 * 수집첩 열쇠·들고 다니는 소품 기억 (ADR-167). 열쇠는 이 브라우저만 아는 보이지 않는 값(localStorage)이고
 * 서버에는 해시로만 남는다. 저장소를 못 쓰면(시크릿 모드 등) 이 탭 메모리에서만 유지한다.
 */
import { isTrinketKey } from '../game/trinkets';

export const COLLECTION_KEY = 'weather_chat_collection_key';
export const CARRIED_KEY = 'weather_chat_carried';

type Store = Pick<Storage, 'getItem' | 'setItem'>;

function defaultStore(): Store | undefined {
  try { return globalThis.localStorage; } catch { return undefined; }
}

let memoryKey: string | null = null;

/** 32바이트 무작위 → base64url 43자 */
export function newCollectionKey(bytes: Uint8Array = crypto.getRandomValues(new Uint8Array(32))): string {
  let bin = '';
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export const isCollectionKey = (v: unknown): v is string => typeof v === 'string' && /^[A-Za-z0-9_-]{43,64}$/.test(v);

/** 저장된 열쇠(없으면 null). 새로 만들지 않는다 */
export function peekCollectionKey(store: Store | undefined = defaultStore()): string | null {
  try {
    const v = store?.getItem(COLLECTION_KEY);
    if (isCollectionKey(v)) return v;
  } catch { /* 무시 */ }
  return memoryKey;
}

/** 저장된 열쇠, 없으면 새로 만들어 기억한다(제보할 때) */
export function ensureCollectionKey(store: Store | undefined = defaultStore()): string {
  const have = peekCollectionKey(store);
  if (have) return have;
  const k = newCollectionKey();
  saveCollectionKey(k, store);
  return k;
}

export function saveCollectionKey(key: string, store: Store | undefined = defaultStore()): void {
  memoryKey = key;
  try { store?.setItem(COLLECTION_KEY, key); } catch { /* 메모리에는 남는다 */ }
}

export function loadCarried(store: Store | undefined = defaultStore()): string | null {
  try {
    const v = store?.getItem(CARRIED_KEY);
    return isTrinketKey(v) ? v : null;
  } catch { return null; }
}

export function saveCarried(key: string | null, store: Store | undefined = defaultStore()): void {
  try { store?.setItem(CARRIED_KEY, key ?? ''); } catch { /* 무시 */ }
}

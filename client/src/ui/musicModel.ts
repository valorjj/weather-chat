import { BGM_FILES, type BgmKey } from '../assets/manifest';

/** 켰을 때 기본 볼륨 30% (ADR-105). 바꿀 곳은 여기 한 곳 */
export const MUSIC_VOLUME = 0.3;
/** 켜고 끌 때 볼륨 램프 시간(ms) */
export const MUSIC_FADE_MS = 700;
export const MUSIC_STORAGE_KEY = 'weather_chat_music';

/** 지금 틀 곡 키. 날씨별 곡이 생기면 인자(날씨 등)를 받아 고른다. 지금은 늘 잔잔한 곡 */
export function pickBgmKey(_ctx: { weather?: string } = {}): BgmKey {
  return 'bgm_calm';
}
export const bgmUrl = (key: BgmKey): string => BGM_FILES[key];

/** 볼륨을 target 쪽으로 최대 maxDelta만큼 옮긴다(0~1로 자른다) */
export function fadeStep(current: number, target: number, maxDelta: number): number {
  const next = Math.abs(target - current) <= maxDelta ? target : current + Math.sign(target - current) * maxDelta;
  return Math.min(1, Math.max(0, next));
}

type StoreLike = Pick<Storage, 'getItem' | 'setItem'>;
const defaultStore = (): StoreLike | null => { try { return window.localStorage; } catch { return null; } };

/** 켜짐으로 기억돼 있는가(읽기 실패·없음 = 꺼짐) */
export function readMusicPref(store: StoreLike | null = defaultStore()): boolean {
  try { return store?.getItem(MUSIC_STORAGE_KEY) === '1'; } catch { return false; }
}
export function writeMusicPref(on: boolean, store: StoreLike | null = defaultStore()): void {
  try { store?.setItem(MUSIC_STORAGE_KEY, on ? '1' : '0'); } catch { /* 저장 못 해도 동작은 계속 */ }
}

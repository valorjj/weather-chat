import { FONT } from './manifest';

/**
 * Galmuri11을 등록하고 로딩이 끝날 때까지 기다린다(ADR-031).
 * 실패하거나 시간이 지나도 예외를 던지지 않는다. 이름표·말풍선은 CSS 폴백 체인(시스템 폰트)으로 계속 동작한다.
 */
export async function loadGameFont(timeoutMs = 3000): Promise<boolean> {
  try {
    if (typeof document === 'undefined' || !('fonts' in document) || typeof FontFace === 'undefined') return false;
    const face = new FontFace(FONT.family, `url(${FONT.url}) format('woff2')`, { display: 'swap' });
    document.fonts.add(face);
    const loaded = await Promise.race([
      face.load().then(() => true),
      new Promise<boolean>((resolve) => window.setTimeout(() => resolve(false), timeoutMs)),
    ]);
    if (loaded) await document.fonts.load(`${FONT.basePx}px ${FONT.family}`, '가');
    return loaded;
  } catch {
    return false;
  }
}

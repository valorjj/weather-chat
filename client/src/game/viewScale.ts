/**
 * 화면 폭에 맞춘 캔버스 배율 계산 (ADR-034).
 * 넓은 화면(>=960px)은 기존처럼 정수 2배로 그리고, 좁은 화면은 정수 3배로 그린 뒤
 * CSS로 폭에 맞춰 줄인다. 3배로 그린 것을 부드럽게 줄이므로 도트 폭이 들쭉날쭉해 보이지 않는다.
 */
export const NATIVE_WIDTH = 480;
export const DESKTOP_BREAKPOINT = 960;

/** Phaser zoom: 화면 폭이 960 이상이면 2, 아니면 3 */
export function pickZoom(viewportWidth: number): 2 | 3 {
  return viewportWidth >= DESKTOP_BREAKPOINT ? 2 : 3;
}

/** 원본 픽셀(480폭 기준) → 화면 CSS 픽셀 배율 */
export function displayScale(canvasCssWidth: number): number {
  return canvasCssWidth > 0 ? canvasCssWidth / NATIVE_WIDTH : 2;
}

/**
 * 이름표·말풍선 묶음의 위치를 스테이지 안으로 보정한다.
 * (x, y) = 묶음 아래 중앙 앵커(화면 픽셀), w/h = 묶음의 최대 폭·높이.
 */
export function clampLabel(
  x: number, y: number, w: number, h: number, stageW: number, stageH: number,
): { x: number; y: number } {
  const half = w / 2;
  const cx = stageW <= w ? stageW / 2 : Math.min(Math.max(x, half), stageW - half);
  const cy = stageH <= h ? stageH : Math.min(Math.max(y, h), stageH);
  return { x: cx, y: cy };
}

/**
 * 화면 폭에 맞춘 캔버스 배율 계산 (ADR-034).
 * 넓은 화면(>=960px)은 기존처럼 정수 2배로 그리고, 좁은 화면은 정수 3배로 그린 뒤
 * CSS로 폭에 맞춰 줄인다. 3배로 그린 것을 부드럽게 줄이므로 도트 폭이 들쭉날쭉해 보이지 않는다.
 */
export const NATIVE_WIDTH = 480;
export const NATIVE_HEIGHT = 320;
export const DESKTOP_BREAKPOINT = 960;

/** Phaser zoom(옛 규칙): 화면 폭이 960 이상이면 2, 아니면 3. 넓은 화면의 실제 배율은 pickViewZoom */
export function pickZoom(viewportWidth: number): 2 | 3 {
  return viewportWidth >= DESKTOP_BREAKPOINT ? 2 : 3;
}

/** 현황판이 캔버스 오른쪽에 붙는 최소 폭(style.css `@media (max-width: 1279px)`와 같은 값)과 그 폭 */
export const PANEL_SIDE_MIN_WIDTH = 1280;
export const PANEL_WIDTH = 320;
/** 캔버스 아래 채팅 입력줄 높이(약 64px) */
export const CHAT_BAR_HEIGHT = 64;
export const MAX_ZOOM = 4;

/**
 * 캔버스 정수 배율 (ADR-099). 960px 미만(휴대폰)은 지금처럼 3배를 그려 CSS로 줄이고,
 * 960px 이상은 오른쪽 현황판(320px, 1280px 이상일 때만 옆)·아래 채팅줄을 뺀 공간에 들어가는
 * 가장 큰 정수 배율(2~4)로 그린다. 공간이 모자라도 2배 아래로는 내리지 않는다(지금과 같음).
 */
export function pickViewZoom(viewportWidth: number, viewportHeight: number): 2 | 3 | 4 {
  if (viewportWidth < DESKTOP_BREAKPOINT) return 3;
  const availW = viewportWidth - (viewportWidth >= PANEL_SIDE_MIN_WIDTH ? PANEL_WIDTH : 0);
  const availH = viewportHeight - CHAT_BAR_HEIGHT;
  const fit = Math.floor(Math.min(availW / NATIVE_WIDTH, availH / NATIVE_HEIGHT));
  return Math.min(MAX_ZOOM, Math.max(2, fit)) as 2 | 3 | 4;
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

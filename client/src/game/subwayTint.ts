/**
 * 지하 승강장 껍데기(decor/subway_shell.png, 480x320)의 노선색 칠하기 (R18, ADR-120·122, docs/10-regions.md §17.4).
 * 원본은 노선색 자리를 마젠타 키 3색(M0 기본 / M1 어둡게 / M2 밝게)으로만 칠해 두었다. 장소에 들어갈 때 대표 노선색으로 한 번 바꿔 Phaser 텍스처로 쓰고,
 * 같은 색은 캐시한다(장소를 바꾸면 새 색으로 다시 칠한다). 정확히 일치하는 픽셀만 바꾸므로 키가 아닌 픽셀은 그대로다. 순수 함수라 vitest로 검증한다.
 *
 * 밝은 노선(9호선 금색·경의중앙 등, 밝기 > 0.62)은 석재 바닥과 가까워 안전선·승차 위치·출구 화살표가 흐리다 → 바닥 영역(FLOOR_MARKS)의 키 픽셀만 진한 음영으로 칠한다(ADR-122).
 */
import { hexLuma } from './placeSign';

export const SHELL_W = 480;
export const SHELL_H = 320;
/** 바닥 위 표시가 있는 영역(좌우 벽 사이, 점자블록 줄 ~ 아래 벽 위). 벽·천장·열차의 노선색 띠는 이 밖이라 밝은 노선도 원래 색 그대로 칠한다 */
export const FLOOR_MARKS = { x0: 14, x1: 466, y0: 60, y1: 300 } as const;

type Rgb = [number, number, number];
const KEYS: { rgb: Rgb; slot: 0 | 1 | 2 }[] = [
  { rgb: [255, 0, 255], slot: 0 }, // M0
  { rgb: [200, 0, 200], slot: 1 }, // M1
  { rgb: [255, 150, 255], slot: 2 }, // M2
];

const hexRgb = (hex: string): Rgb => { const n = parseInt(hex.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const shade = (c: Rgb, k: number): Rgb => [Math.round(c[0] * k), Math.round(c[1] * k), Math.round(c[2] * k)];
const lighten = (c: Rgb, k: number): Rgb => [Math.round(c[0] + (255 - c[0]) * k), Math.round(c[1] + (255 - c[1]) * k), Math.round(c[2] + (255 - c[2]) * k)];

/** 키 슬롯(0 기본·1 어둡게·2 밝게) → 칠할 색. dark=true면 밝은 노선의 바닥 표시용 진한 음영 */
export function tintColors(hex: string, dark: boolean): [Rgb, Rgb, Rgb] {
  const c = hexRgb(hex);
  return dark ? [shade(c, 0.52), shade(c, 0.36), shade(c, 0.7)] : [c, shade(c, 0.7), lighten(c, 0.45)];
}

/** RGBA 배열(width 폭)의 키 픽셀을 hex 노선색으로 바꾼다(제자리 수정). 바뀐 픽셀 수를 돌려준다 */
export function tintShellData(data: Uint8ClampedArray, width: number, hex: string): number {
  const light = hexLuma(hex) > 0.62;
  const normal = tintColors(hex, false);
  const dark = tintColors(hex, true);
  let n = 0;
  for (let i = 0; i < data.length; i += 4) {
    if (data[i + 3] === 0) continue;
    const r = data[i], g = data[i + 1], b = data[i + 2];
    if (g !== 0 && !(r === 255 && g === 150 && b === 255)) continue; // 키는 G가 0이거나 M2(255,150,255)
    const key = KEYS.find((k) => k.rgb[0] === r && k.rgb[1] === g && k.rgb[2] === b);
    if (!key) continue;
    const p = i / 4;
    const x = p % width, y = Math.floor(p / width);
    const inFloor = x >= FLOOR_MARKS.x0 && x < FLOOR_MARKS.x1 && y >= FLOOR_MARKS.y0 && y < FLOOR_MARKS.y1;
    const c = (light && inFloor ? dark : normal)[key.slot];
    data[i] = c[0]; data[i + 1] = c[1]; data[i + 2] = c[2];
    n++;
  }
  return n;
}

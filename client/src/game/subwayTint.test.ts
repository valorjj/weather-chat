import { describe, expect, it } from 'vitest';
import { FLOOR_MARKS, SHELL_W, tintColors, tintShellData } from './subwayTint';

/** 480x320 투명 위에 (x,y)에 한 픽셀씩 칠한 RGBA */
type Px = [number, number, number, number];
function shell(px: { x: number; y: number; c: Px }[]): Uint8ClampedArray {
  const d = new Uint8ClampedArray(SHELL_W * 320 * 4);
  for (const { x, y, c } of px) d.set(c, (y * SHELL_W + x) * 4);
  return d;
}
const at = (d: Uint8ClampedArray, x: number, y: number) => Array.from(d.slice((y * SHELL_W + x) * 4, (y * SHELL_W + x) * 4 + 4));

const M0: Px = [255, 0, 255, 255];
const M1: Px = [200, 0, 200, 255];
const M2: Px = [255, 150, 255, 255];

describe('지하 승강장 껍데기 노선색 칠하기 (R18)', () => {
  const wall = { x: 100, y: 13 }; // 천장 아래 노선색 띠
  const floor = { x: 100, y: 68 }; // 바닥 안전선
  const px: { x: number; y: number; c: Px }[] = [{ ...wall, c: M0 }, { x: 101, y: 13, c: M1 }, { x: 102, y: 13, c: M2 }, { ...floor, c: M0 }, { x: 101, y: 68, c: M1 }, { x: 102, y: 68, c: M2 }, { x: 50, y: 50, c: [10, 20, 30, 255] }, { x: 51, y: 50, c: [255, 0, 254, 255] }];

  it('키 3색은 노선색·0.7배·밝게로, 키가 아닌 픽셀(근사 마젠타 포함)은 그대로', () => {
    const d = shell(px);
    expect(tintShellData(d, SHELL_W, '#00A84D')).toBe(6);
    expect(at(d, 100, 13)).toEqual([0, 168, 77, 255]);
    expect(at(d, 101, 13)).toEqual([0, 118, 54, 255]);
    expect(at(d, 102, 13)).toEqual([115, 207, 157, 255]); // 노선색 + (255-색)*0.45
    expect(at(d, 50, 50)).toEqual([10, 20, 30, 255]);
    expect(at(d, 51, 50)).toEqual([255, 0, 254, 255]);
    expect(at(d, 0, 0)).toEqual([0, 0, 0, 0]);
  });

  it('어두운 노선은 바닥도 벽도 같은 색', () => {
    const d = shell(px);
    tintShellData(d, SHELL_W, '#00A84D');
    expect(at(d, 100, 68)).toEqual(at(d, 100, 13));
  });

  it('밝은 노선(9호선 금색)은 바닥 표시만 진한 음영, 벽 띠는 원래 색', () => {
    const d = shell(px);
    tintShellData(d, SHELL_W, '#BDB092');
    expect(at(d, 100, 13)).toEqual([189, 176, 146, 255]);
    const [m0, m1, m2] = tintColors('#BDB092', true);
    expect(at(d, 100, 68)).toEqual([...m0, 255]);
    expect(at(d, 101, 68)).toEqual([...m1, 255]);
    expect(at(d, 102, 68)).toEqual([...m2, 255]);
    // 바닥 석재(밝기 약 0.86)와 안전선의 밝기 차이가 크다
    const luma = (c: number[]) => (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255;
    expect(luma([224, 220, 208]) - luma(m0)).toBeGreaterThan(0.4);
  });

  it('바닥 영역 경계', () => {
    expect(FLOOR_MARKS).toEqual({ x0: 14, x1: 466, y0: 60, y1: 300 });
    const d = shell([{ x: 13, y: 68, c: M0 }, { x: 14, y: 68, c: M0 }, { x: 466, y: 68, c: M0 }, { x: 100, y: 59, c: M0 }, { x: 100, y: 300, c: M0 }]);
    tintShellData(d, SHELL_W, '#BDB092');
    expect(at(d, 13, 68)).toEqual([189, 176, 146, 255]); // 좌우 벽 띠는 원래 색
    expect(at(d, 14, 68)).not.toEqual([189, 176, 146, 255]);
    expect(at(d, 466, 68)).toEqual([189, 176, 146, 255]);
    expect(at(d, 100, 59)).toEqual([189, 176, 146, 255]);
    expect(at(d, 100, 300)).toEqual([189, 176, 146, 255]); // 아래 벽 띠
  });
});

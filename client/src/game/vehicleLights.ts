/**
 * 차량 밤 불빛의 순수 계산 (ADR-101 ①). 새 에셋 없이 기존 버스·택시 그림에서 창문 칸(회청색 유리 색)을 찾아
 * 따뜻한 불빛 칸으로 바꾸고, 전조등·미등 위치는 그림별 표로 둔다. 모든 그림은 오른쪽을 보는 방향이 원본이다(왼쪽 진행은 뒤집어 그린다).
 */

/** 그림 안 한 점 + 방향 없는 작은 불빛 */
export interface Lamp { x: number; y: number }

export interface VehicleLightSpec {
  /** 창문 칸을 찾는 세로 한계(이 행 아래는 바퀴라 제외) */
  maxY: number;
  head: readonly Lamp[];
  tail: readonly Lamp[];
}

/** 키 = 텍스처 키(`decor_` + 그림 이름). 좌표는 원본(오른쪽 보기) 기준 px */
export const VEHICLE_LIGHTS: Record<string, VehicleLightSpec> = {
  decor_bus_blue: { maxY: 20, head: [{ x: 90, y: 25 }], tail: [{ x: 2, y: 20 }] },
  decor_bus_green: { maxY: 20, head: [{ x: 91, y: 25 }], tail: [{ x: 2, y: 21 }] },
  // 2층 버스: 바퀴(허브가 유리와 같은 회청색, y 33~40)는 켜지지 않게 maxY 33, 미등은 차체 왼쪽 끝 주황 칸 높이(y 31)
  decor_bus_red2: { maxY: 33, head: [{ x: 91, y: 34 }], tail: [{ x: 2, y: 31 }] },
  decor_taxi_side: { maxY: 18, head: [{ x: 41, y: 18 }], tail: [{ x: 4, y: 19 }] },
  decor_taxi: { maxY: 0, head: [{ x: 8, y: 24 }, { x: 23, y: 24 }], tail: [] },
};

/** 창문 유리로 보이는 색인가: 어두운 회청색(r 55~100, b가 r보다 28~62 큼, b 95~135) */
export function isPane(r: number, g: number, b: number, a: number): boolean {
  return a > 200 && r >= 55 && r <= 100 && b >= 95 && b <= 135 && b - r >= 28 && b - r <= 62 && g >= r && g <= b;
}

/** RGBA 배열에서 창문 칸(픽셀 인덱스 y*w+x)을 모은다. y >= maxY 는 제외 */
export function paneIndexes(data: ArrayLike<number>, w: number, h: number, maxY: number): number[] {
  const out: number[] = [];
  for (let y = 0; y < Math.min(h, maxY); y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      if (isPane(data[i], data[i + 1], data[i + 2], data[i + 3])) out.push(y * w + x);
    }
  }
  return out;
}

/** 뒤집어 그릴 때(왼쪽 진행) 불빛 x */
export function lampX(l: Lamp, w: number, flipX: boolean): number {
  return flipX ? w - 1 - l.x : l.x;
}

/** 전조등이 비추는 방향(+1 오른쪽, -1 왼쪽) */
export function facing(flipX: boolean): 1 | -1 {
  return flipX ? -1 : 1;
}

/**
 * 창문 칸 사이 작은 틈(유리 반사 줄무늬·창틀)을 메운다: 같은 줄·같은 열에서 창문 칸 사이가 maxGap 이하이면 그 사이도 창문.
 * 단, 같은 줄에서 틈이 maxGap보다 크면(문·기둥) 그대로 둔다. 반환 = 새 인덱스 집합(정렬됨)
 */
export function closeGaps(idx: readonly number[], w: number, h: number, maxGap = 2): number[] {
  const on = new Uint8Array(w * h);
  for (const i of idx) on[i] = 1;
  const out = on.slice();
  for (let y = 0; y < h; y++) {
    let last = -1;
    for (let x = 0; x < w; x++) {
      if (!on[y * w + x]) continue;
      if (last >= 0 && x - last - 1 <= maxGap) for (let k = last + 1; k < x; k++) out[y * w + k] = 1;
      last = x;
    }
  }
  const mid = out.slice();
  for (let x = 0; x < w; x++) {
    let last = -1;
    for (let y = 0; y < h; y++) {
      if (!mid[y * w + x]) continue;
      if (last >= 0 && y - last - 1 <= maxGap) for (let k = last + 1; k < y; k++) out[k * w + x] = 1;
      last = y;
    }
  }
  const res: number[] = [];
  for (let i = 0; i < out.length; i++) if (out[i]) res.push(i);
  return res;
}

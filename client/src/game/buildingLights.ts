import { CBD_WINDOWS } from './cbdWindows';
import { PARK_FAR_WINDOWS } from './parkFarWindows';
import { closeGaps } from './vehicleLights';

/**
 * 빌딩 줄 창문 불빛의 순수 계산 (ADR-101 ④). 거리 그림(street_row*)에서 창문 유리 칸(청록·하늘색 유리)을 찾아
 * 덩어리(연결 성분)로 묶고, 장소 id로 어느 창이 켜질지 결정적으로 정한다. 그림은 수정하지 않는다.
 * 하늘·실루엣(그림 위쪽)과 가게 차양 띠(얇고 넓은 파랑)는 제외한다.
 */

/** 이 행 위는 하늘·건물 윗단이라 창문 후보에서 뺀다 */
export const WINDOW_MIN_Y = 26;

/** 창문 유리로 보이는 색인가: 청록~하늘색(b가 r보다 28 이상 크고, g도 r보다 14 이상 크며 b ≥ g). 어두운 청록 유리(64,104,120)부터 밝은 하늘색(136,200,232)까지 */
export function isGlass(r: number, g: number, b: number, a: number): boolean {
  return a > 200 && b >= 90 && b - r >= 28 && g - r >= 14 && b >= g && r <= 190;
}

/** 창문 덩어리 하나(경계 상자 [x0,x1]×[y0,y1], 양끝 포함) */
export interface WindowRect {
  x0: number; y0: number; x1: number; y1: number;
  /** 유리 칸 수 */
  area: number;
  /** 가게 진열창·문(1층 큰 유리). 아니면 작은 창 */
  big: boolean;
}

/** 창 하나의 최대 너비(이보다 넓으면 차양 띠에 이어 붙은 덩어리로 보고 버린다) */
export const MAX_WINDOW_W = 56;

/** 큰 유리(진열창·문)로 보는 경계 상자 넓이 기준 */
export const BIG_AREA = 330;

/** RGBA 배열 → 창문 덩어리 목록(위→아래, 왼→오른 순). minY 위는 제외 */
export function findWindows(data: ArrayLike<number>, w: number, h: number, minY = WINDOW_MIN_Y): WindowRect[] {
  const raw: number[] = [];
  for (let y = Math.max(0, minY); y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      if (isGlass(data[i], data[i + 1], data[i + 2], data[i + 3])) raw.push(y * w + x);
    }
  }
  const mask = new Uint8Array(w * h);
  for (const i of closeGaps(raw, w, h, 2)) mask[i] = 1; // 반사 줄무늬·창틀 틈을 메운다
  const seen = new Uint8Array(w * h);
  const out: WindowRect[] = [];
  for (let s = 0; s < mask.length; s++) {
    if (!mask[s] || seen[s]) continue;
    let x0 = w, y0 = h, x1 = -1, y1 = -1, area = 0;
    const stack = [s];
    seen[s] = 1;
    while (stack.length > 0) {
      const p = stack.pop()!;
      const px = p % w, py = (p - px) / w;
      area++;
      if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py;
      if (px > 0 && mask[p - 1] && !seen[p - 1]) { seen[p - 1] = 1; stack.push(p - 1); }
      if (px < w - 1 && mask[p + 1] && !seen[p + 1]) { seen[p + 1] = 1; stack.push(p + 1); }
      if (py > 0 && mask[p - w] && !seen[p - w]) { seen[p - w] = 1; stack.push(p - w); }
      if (py < h - 1 && mask[p + w] && !seen[p + w]) { seen[p + w] = 1; stack.push(p + w); }
    }
    const bw = x1 - x0 + 1, bh = y1 - y0 + 1;
    if (bh < 7 || bw < 6) continue; // 얇은 띠(차양 줄무늬)·점
    if (area / (bw * bh) < 0.3) continue; // 듬성듬성한 것(간판 글자 등)
    if (bw / bh > 6 || bw > MAX_WINDOW_W) continue; // 아주 납작한 띠·여러 창이 차양 띠로 이어진 덩어리
    out.push({ x0, y0, x1, y1, area, big: bw * bh >= BIG_AREA });
  }
  return out.sort((a, b) => a.y0 - b.y0 || a.x0 - b.x0);
}

/** 문자열 → 32비트 해시(FNV-1a) */
export function hash32(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return h >>> 0;
}

/** 켜질 확률: 큰 유리(가게 진열창)는 거의 항상, 작은 창은 절반쯤 */
export const LIT_CHANCE = { big: 0.85, small: 0.5 };

/** 오피스 지구(modern_cbd) 외벽은 '야근' 느낌으로 작은 창도 더 많이 켠다(T69) */
export const CBD_LIT_CHANCE = { big: 0.9, small: 0.68 };

/** 장소 id·창 위치로 켜질 창을 결정적으로 고른다(같은 입력 = 같은 결과). 순서는 rects와 같다. chance 로 켜질 확률을 바꾼다(기본 LIT_CHANCE) */
export function pickLit(rects: readonly WindowRect[], seed: string, chance: { big: number; small: number } = LIT_CHANCE): boolean[] {
  return rects.map((r) => {
    const u = hash32(`${seed}|${r.x0},${r.y0}`) / 0x100000000;
    return u < (r.big ? chance.big : chance.small);
  });
}

/** 켜진 창의 경계 상자 안 모든 칸의 인덱스(y*w+x). 큰 유리는 true */
export function litPixels(rects: readonly WindowRect[], lit: readonly boolean[], w: number): { idx: number; big: boolean }[] {
  const out: { idx: number; big: boolean }[] = [];
  rects.forEach((r, k) => {
    if (!lit[k]) return;
    for (let y = r.y0; y <= r.y1; y++) for (let x = r.x0; x <= r.x1; x++) out.push({ idx: y * w + x, big: r.big });
  });
  return out;
}

/**
 * 가게 진열창은 안쪽 진열 물건 색이 많아 유리 색 판정으로는 일부만 잡힌다. 외벽(facade)마다 한 번 눈으로 확인해 둔 진열창·큰 유리 칸 [x0,y0,x1,y1](양끝 포함).
 * 외벽: F3 = 변형 0·3, F1 = 변형 1·4, F2 = 변형 2·5 (tools/map_variants.py). 하늘만 다르므로 창 위치는 같다.
 */
const FACADE_WINDOWS: Record<'F3' | 'F1' | 'F2', readonly (readonly [number, number, number, number])[]> = {
  F3: [[16, 37, 41, 56], [80, 37, 106, 56], [140, 40, 185, 53], [256, 31, 290, 58], [312, 31, 343, 58]],
  F1: [[24, 37, 57, 57], [104, 37, 137, 57], [180, 42, 225, 56], [250, 42, 266, 57], [285, 42, 303, 57]],
  F2: [[12, 30, 55, 50], [104, 30, 148, 50], [212, 34, 260, 57], [262, 34, 294, 57], [337, 28, 369, 47], [431, 28, 462, 47], [391, 38, 408, 58]],
};
const FACADE_BY_VARIANT = ['F3', 'F1', 'F2', 'F3', 'F1', 'F2'] as const;

/** 공원 원경 텍스처 키(`decor_park_far_v1`)의 변형 번호. 아니면 null */
function parkFarVariant(texKey: string): number | null {
  const m = /^decor_park_far_v(\d+)$/.exec(texKey);
  return m ? Number(m[1]) : null;
}

/**
 * 밤 불빛을 그림으로 미리 구워 둔 외벽 띠(hanok_old_town, T68)의 덧그림 텍스처 키. `decor_hanok_wall_v1` → `decor_hanok_glow_v1`, 그 밖은 null.
 * 담장 조명·문·한옥 창을 창문 표 대신 구운 그림으로 켜서, 이름판 자리(slot)를 도구가 미리 마스크한다(tools/build_hanok_old_town.py).
 */
export function bakedGlowKey(texKey: string): string | null {
  if (texKey === 'decor_alley_row_v3') return 'decor_alley_glow_v3'; // 을지로 레트로 골목(alley_market 변형 3, T70): 네온·백열등·창을 구움
  if (texKey === 'decor_office_wall') return 'decor_office_glow'; // 사무실(office_floor, T74): 창밖 도시 불빛·별·모니터 번짐을 구움
  const m = /^decor_hanok_wall_v(\d+)$/.exec(texKey);
  return m ? `decor_hanok_glow_v${m[1]}` : null;
}

/** modern_cbd 외벽 텍스처 키(`decor_cbd_wall_v1`)의 변형 번호. 아니면 null */
export function cbdWallVariant(texKey: string): number | null {
  const m = /^decor_cbd_wall_v(\d+)$/.exec(texKey);
  return m ? Number(m[1]) : null;
}

/** 텍스처 키(`decor_street_row`·`decor_street_row_v3`·공원 원경 `decor_park_far_v1`·오피스 외벽 `decor_cbd_wall_v1`)의 창문 표. 모르는 이름이면 빈 목록(유리 색 판정만 쓴다) */
export function facadeWindows(texKey: string): readonly (readonly [number, number, number, number])[] {
  const pv = parkFarVariant(texKey);
  if (pv !== null) return PARK_FAR_WINDOWS[pv] ?? [];
  const cv = cbdWallVariant(texKey);
  if (cv !== null) return CBD_WINDOWS[cv] ?? [];
  const m = /^decor_street_row(?:_v(\d+))?$/.exec(texKey);
  if (!m) return [];
  const f = FACADE_BY_VARIANT[m[1] ? Number(m[1]) : 0];
  return f ? FACADE_WINDOWS[f] : [];
}

/** 유리 색으로 찾은 창 + 눈으로 확인한 진열창 표를 합친다(표와 겹치는 자동 창은 표가 이긴다). 순서는 위→아래, 왼→오른 */
export function mergeWindows(auto: readonly WindowRect[], table: readonly (readonly [number, number, number, number])[]): WindowRect[] {
  const fromTable: WindowRect[] = table.map(([x0, y0, x1, y1]) => ({ x0, y0, x1, y1, area: (x1 - x0 + 1) * (y1 - y0 + 1), big: (x1 - x0 + 1) * (y1 - y0 + 1) >= BIG_AREA }));
  const overlaps = (a: WindowRect, b: WindowRect): boolean => a.x0 <= b.x1 && b.x0 <= a.x1 && a.y0 <= b.y1 && b.y0 <= a.y1;
  const kept = auto.filter((a) => !fromTable.some((t) => overlaps(a, t)));
  return [...kept, ...fromTable].sort((a, b) => a.y0 - b.y0 || a.x0 - b.x0);
}

/** 그림 한 장의 창문 목록(유리 색 판정 + 외벽 표) */
export function windowsOf(texKey: string, data: ArrayLike<number>, w: number, h: number): WindowRect[] {
  // 공원 원경은 물·하늘이 유리색으로 잡히니 색 판정을 쓰지 않고 도구가 만든 창문 칸 표만 쓴다(tools/build_riverside_park.py)
  // 오피스 외벽(cbd_wall)도 유리색이 사방에 있어 색 판정을 쓰지 않고 도구가 만든 창문 칸 표만 쓴다(tools/build_modern_cbd.py)
  if (parkFarVariant(texKey) !== null || cbdWallVariant(texKey) !== null) return mergeWindows([], facadeWindows(texKey));
  return mergeWindows(findWindows(data, w, h), facadeWindows(texKey));
}

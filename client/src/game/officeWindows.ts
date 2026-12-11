/**
 * 실내 맵(office_floor)의 통창 영역(T74, ADR-151). 비·눈·하늘 톤·밤 톤은 창 영역에만 보여야 하므로
 * 맵의 `window` 사각형에서 그 위에 겹쳐 그려지는 이름판·전광판 슬롯을 뺀 직사각형 조각들을 돌려준다.
 * 조각들은 서로 겹치지 않는다(입자 수·알파가 겹쳐 짙어지지 않게).
 */
import type { Rect } from './mapFeatures';

const overlaps = (a: Rect, b: Rect): boolean => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** r 에서 hole 을 뺀 남은 영역(최대 4조각: 위·아래 띠, 왼쪽·오른쪽) */
function subtract(r: Rect, hole: Rect): Rect[] {
  if (!overlaps(r, hole)) return [r];
  const out: Rect[] = [];
  const hx0 = Math.max(r.x, hole.x), hx1 = Math.min(r.x + r.w, hole.x + hole.w);
  const hy0 = Math.max(r.y, hole.y), hy1 = Math.min(r.y + r.h, hole.y + hole.h);
  if (hy0 > r.y) out.push({ x: r.x, y: r.y, w: r.w, h: hy0 - r.y });
  if (hy1 < r.y + r.h) out.push({ x: r.x, y: hy1, w: r.w, h: r.y + r.h - hy1 });
  if (hx0 > r.x) out.push({ x: r.x, y: hy0, w: hx0 - r.x, h: hy1 - hy0 });
  if (hx1 < r.x + r.w) out.push({ x: hx1, y: hy0, w: r.x + r.w - hx1, h: hy1 - hy0 });
  return out;
}

/** 창 사각형들에서 슬롯(이름판·전광판)을 뺀 조각들 */
export function windowPieces(windows: readonly Rect[], slots: readonly (Rect | null)[]): Rect[] {
  let pieces = windows.map((w) => ({ ...w }));
  for (const slot of slots) {
    if (!slot) continue;
    pieces = pieces.flatMap((p) => subtract(p, slot));
  }
  return pieces.filter((p) => p.w > 0 && p.h > 0);
}

/** 면적에 비례해 조각 하나를 고른다. r 은 [0,1) */
export function pickPiece(pieces: readonly Rect[], r: number): Rect | null {
  const total = pieces.reduce((n, p) => n + p.w * p.h, 0);
  if (total <= 0) return null;
  let t = r * total;
  for (const p of pieces) {
    t -= p.w * p.h;
    if (t < 0) return p;
  }
  return pieces[pieces.length - 1];
}

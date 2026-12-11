import { describe, expect, it } from 'vitest';
import type { Rect } from './mapFeatures';
import { pickPiece, windowPieces } from './officeWindows';

const WINDOW: Rect = { x: 8, y: 12, w: 464, h: 58 }; // office_floor 통창 (T74)
const SIGN: Rect = { x: 152, y: 0, w: 176, h: 66 };
const BOARD: Rect = { x: 362, y: 2, w: 116, h: 36 };

const area = (r: Rect) => r.w * r.h;
const inter = (a: Rect, b: Rect): number => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

describe('windowPieces: 통창에서 이름판·전광판 슬롯을 뺀 비·눈·밤 톤 영역', () => {
  const pieces = windowPieces([WINDOW], [SIGN, BOARD]);

  it('슬롯과 겹치지 않고 서로도 겹치지 않으며 창 밖으로 나가지 않는다', () => {
    for (const p of pieces) {
      expect(inter(p, SIGN)).toBe(0);
      expect(inter(p, BOARD)).toBe(0);
      expect(inter(p, WINDOW)).toBe(area(p));
    }
    for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) expect(inter(pieces[i], pieces[j])).toBe(0);
  });

  it('넓이 합 = 창 넓이 - 슬롯과 겹친 넓이(슬롯끼리 겹치지 않는다)', () => {
    const total = pieces.reduce((n, p) => n + area(p), 0);
    expect(total).toBe(area(WINDOW) - inter(WINDOW, SIGN) - inter(WINDOW, BOARD));
    expect(total).toBeGreaterThan(0);
  });

  it('왼쪽 창·오른쪽 창 양쪽에 조각이 있고 바닥(y>=창 아래 끝)에는 없다', () => {
    expect(pieces.some((p) => p.x + p.w <= SIGN.x)).toBe(true);
    expect(pieces.some((p) => p.x >= SIGN.x + SIGN.w)).toBe(true);
    for (const p of pieces) expect(p.y + p.h).toBeLessThanOrEqual(WINDOW.y + WINDOW.h);
  });

  it('슬롯이 없거나 창과 안 겹치면 창 그대로, 슬롯이 창을 다 덮으면 빈 목록', () => {
    expect(windowPieces([WINDOW], [null])).toEqual([WINDOW]);
    expect(windowPieces([WINDOW], [{ x: 0, y: 200, w: 50, h: 50 }])).toEqual([WINDOW]);
    expect(windowPieces([WINDOW], [{ x: 0, y: 0, w: 480, h: 80 }])).toEqual([]);
    expect(windowPieces([], [SIGN])).toEqual([]);
  });
});

describe('pickPiece: 면적 비례 선택', () => {
  const pieces: Rect[] = [{ x: 0, y: 0, w: 10, h: 10 }, { x: 20, y: 0, w: 30, h: 10 }];
  it('r 이 작으면 앞 조각, 크면 뒤 조각(넓이 100 : 300)', () => {
    expect(pickPiece(pieces, 0)).toBe(pieces[0]);
    expect(pickPiece(pieces, 0.24)).toBe(pieces[0]);
    expect(pickPiece(pieces, 0.26)).toBe(pieces[1]);
    expect(pickPiece(pieces, 0.999)).toBe(pieces[1]);
  });
  it('빈 목록은 null', () => {
    expect(pickPiece([], 0.5)).toBeNull();
  });
});

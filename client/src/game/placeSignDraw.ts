import { FONT } from '../assets/manifest';
import { roundedRuns, roundedRunsR, type DrawOp, type Measure, type SignLayout } from './placeSign';

/**
 * 이름판 그리기(R7, ADR-086 개정): 레이아웃의 명령을 캔버스에 칠한다. 글자는 Galmuri11 웹폰트를 12px(정수배, 갈무리 12px 격자)로 그린 뒤
 * 알파 임계값(≥128 → 불투명, 미만 → 투명)으로 반투명 가장자리를 없애 도트처럼 보이게 한다.
 * 폰트가 아직 안 올라왔을 때는 CSS 폴백 폰트로 그려지므로 호출하는 쪽이 폰트 로딩 뒤에 다시 그린다.
 */

const fontOf = (px: number): string => `${px}px ${FONT.family}, 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif`;

let measureCtx: CanvasRenderingContext2D | null = null;

/** 캔버스로 글자 너비를 재는 Measure (정수로 올림) */
export const canvasMeasure: Measure = (text, px) => {
  measureCtx ??= document.createElement('canvas').getContext('2d')!;
  measureCtx.font = fontOf(px);
  return Math.ceil(measureCtx.measureText(text).width);
};

/** Galmuri11이 쓸 수 있는 상태가 될 때까지 기다린다(실패·시간 초과는 조용히 넘어감) */
export async function waitForSignFont(timeoutMs = 3000): Promise<void> {
  try {
    if (typeof document === 'undefined' || !('fonts' in document)) return;
    await Promise.race([
      Promise.all([document.fonts.load(`${FONT.basePx}px ${FONT.family}`, '가'), document.fonts.load(`${FONT.basePx * 2}px ${FONT.family}`, '가')]),
      new Promise((r) => window.setTimeout(r, timeoutMs)),
    ]);
  } catch { /* 폴백 폰트로 그린다 */ }
}

function drawPlate(ctx: CanvasRenderingContext2D, o: Extract<DrawOp, { op: 'plate' }>): void {
  ctx.fillStyle = o.border;
  for (const r of roundedRuns(o.w, o.h, o.corner)) ctx.fillRect(o.x + r.x, o.y + r.y, r.w, r.h);
  ctx.fillStyle = o.fill;
  for (const r of roundedRuns(o.w - 2 * o.edge, o.h - 2 * o.edge, Math.max(0, o.corner - 1))) ctx.fillRect(o.x + o.edge + r.x, o.y + o.edge + r.y, r.w, r.h);
}

/** 글자 한 덩어리: 따로 그려 알파를 이진화한 뒤 본 캔버스에 얹는다 */
function drawText(ctx: CanvasRenderingContext2D, o: Extract<DrawOp, { op: 'text' }>): void {
  // 갈무리는 12px 격자라 11px로 그리면 'ㅊ' 가로획·'ㅌ' 가운데 획이 사라진다(T50). 알파벳 기준선에서 위로 11/12 만큼(12px→11행, 24px→22행, 실측)(정수 격자)이 잉크라서, 기준선을 정수 칸에 맞춰야 위·아래 줄이 잘리지 않고 또렷하다.
  // 'top' 기준선은 잉크가 0.7px 위로 삐져나와 윗줄이 잘렸다(캡처로 확인). 내림 글자(g, '(')를 위해 아래 여유 4px.
  const asc = Math.round((o.px * 11) / 12);
  const w = Math.max(1, o.w + 2), h = asc + 4;
  const scratch = document.createElement('canvas');
  scratch.width = w;
  scratch.height = h;
  const s = scratch.getContext('2d', { willReadFrequently: true })!;
  s.font = fontOf(o.px);
  s.textBaseline = 'alphabetic';
  s.fillStyle = o.color;
  s.fillText(o.text, 0, asc);
  const img = s.getImageData(0, 0, w, h);
  const d = img.data;
  const n = parseInt(o.color.slice(1), 16);
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] >= 128) { d[i] = (n >> 16) & 255; d[i + 1] = (n >> 8) & 255; d[i + 2] = n & 255; d[i + 3] = 255; } else d[i + 3] = 0;
  }
  s.putImageData(img, 0, 0);
  ctx.drawImage(scratch, o.x, o.y);
}

/** 레이아웃을 (0,0) 기준으로 칠한다. 캔버스는 layout.w × layout.h 로 미리 만들어 둔다 */
export function paintPlaceSign(ctx: CanvasRenderingContext2D, layout: SignLayout): void {
  ctx.clearRect(0, 0, layout.w, layout.h);
  for (const o of layout.ops) {
    if (o.op === 'plate') drawPlate(ctx, o);
    else if (o.op === 'rect') { ctx.fillStyle = o.color; ctx.fillRect(o.x, o.y, o.w, o.h); }
    else if (o.op === 'rrect') { ctx.fillStyle = o.color; for (const r of roundedRunsR(o.w, o.h, o.r)) ctx.fillRect(o.x + r.x, o.y + r.y, r.w, r.h); }
    else drawText(ctx, o);
  }
}

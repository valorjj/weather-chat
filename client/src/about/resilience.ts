// '몰리거나 고장 나도' 도해의 순수 로직(화면 코드와 분리해 vitest로 검사한다).
import { BACKLOG_LIMIT, CHAIRS, FAULTS, MAX_VISITORS, WINDOWS, type BarGroup, type Fault } from './resilienceData';

export interface Allocation {
  /** 창구에서 AI 차례를 받는 사람 */
  windows: number;
  /** 대기 의자에 앉은 사람 */
  chairs: number;
  /** 기다리지 않고 빠른 창구(규칙 정리기)로 바로 간 사람 */
  fast: number;
}

/** 동시에 n명이 제보할 때의 배분(ADR-036). 범위를 벗어난 n은 0~MAX_VISITORS로 맞춘다. */
export function allocate(n: number): Allocation {
  const v = Math.min(Math.max(Math.trunc(Number.isFinite(n) ? n : 0), 0), MAX_VISITORS);
  const windows = Math.min(v, WINDOWS);
  const chairs = Math.min(Math.max(v - WINDOWS, 0), CHAIRS);
  return { windows, chairs, fast: v - windows - chairs };
}

export function faultById(id: string): Fault {
  return FAULTS.find((f) => f.id === id) ?? FAULTS[0]!;
}

/** 공이 마지막으로 내려앉는 칸 */
export function landing(f: Fault) {
  return f.hops[f.hops.length - 1]!;
}

/** 막대 길이 비율(0~1). */
export function barRatio(value: number, max: number): number {
  if (!(max > 0) || !(value > 0)) return 0;
  return Math.min(value / max, 1);
}

export function groupMaxOk(g: BarGroup): boolean {
  return g.rows.every((r) => r.bars.every((b) => b.value <= g.max));
}

export const backlogFull = (inFlight: number): boolean => inFlight >= BACKLOG_LIMIT;

/** 사람이 읽는 한 줄 요약(aria-live). */
export function summarize(n: number): string {
  const a = allocate(n);
  const parts = [`창구 ${a.windows}/${WINDOWS}`, `대기 ${a.chairs}/${CHAIRS}`];
  parts.push(a.fast > 0 ? `빠른 창구 ${a.fast}명(기다림 없음)` : '빠른 창구 0명');
  return `동시 ${n}명: ${parts.join(' · ')}`;
}

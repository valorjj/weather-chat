/**
 * 차량 신호 (ADR-102): 초록 12초 → 노랑 3초 → 빨강 10초, 한 바퀴 25초.
 * 벽시계(Date.now()) 기준 순수 계산이라 같은 방 사람들은 서버 메시지 없이도 같은 신호를 본다.
 * 신호등 그림 4곳과 택시·버스가 모두 이 함수 하나를 본다. 보행 신호·사람 캐릭터는 아직 신호를 따르지 않는다.
 */
export type SignalState = 'green' | 'yellow' | 'red';

export const GREEN_MS = 12000;
export const YELLOW_MS = 3000;
export const RED_MS = 10000;
export const CYCLE_MS = GREEN_MS + YELLOW_MS + RED_MS;

/** 시각 nowMs(epoch ms)의 신호. 음수 시각도 안전하다 */
export function signalAt(nowMs: number): SignalState {
  const t = ((nowMs % CYCLE_MS) + CYCLE_MS) % CYCLE_MS;
  if (t < GREEN_MS) return 'green';
  if (t < GREEN_MS + YELLOW_MS) return 'yellow';
  return 'red';
}

/** 지금(벽시계)의 신호. 나중에 밤 불빛 번짐(ADR-101)이 신호등 색을 알아야 할 때 이 함수를 쓴다 */
export function currentSignal(now: () => number = Date.now): SignalState {
  return signalAt(now());
}

/**
 * 정지선(횡단보도 끝)을 넘지 않은 차는 초록이 아니면 선 앞에서 멈춘다. 이미 넘은 차는 그대로 지나간다.
 * x = 차 왼쪽 x, step = 이번 프레임 이동 px(부호 포함), w = 차 폭, span = 횡단보도 [왼쪽 x, 오른쪽 x).
 * 서쪽 진행(dir -1)은 차 앞이 왼쪽 끝이라 횡단보도 오른쪽 끝이 정지선, 동쪽 진행(dir 1)은 앞이 오른쪽 끝이라 왼쪽 끝이 정지선이다.
 * 반환 = 이번 프레임 뒤 차 x (정지선을 넘지 않게 잘림).
 */
export function signalAdvance(x: number, dir: 1 | -1, step: number, w: number, state: SignalState, span: [number, number] | null): number {
  const next = x + step;
  if (state === 'green' || !span) return next;
  if (dir === -1) {
    const line = span[1];
    return x >= line ? Math.max(next, line) : next;
  }
  const line = span[0];
  return x + w <= line ? Math.min(next, line - w) : next;
}

/** 비동기 제보 결과 기다리기 (ADR-174·175). WS `report_result` 와 폴링 중 먼저 오는 것을 쓴다.
 *
 * - 202 응답보다 WS 알림이 먼저 도착할 수 있어(Mock·빈 큐) 모르는 job_id 의 결과는 잠깐 보관한다.
 * - 폴링은 1.5초 간격으로 약 20초(SLOW_AFTER_MS)까지. 넘으면 onSlow 로 안내를 띄우고,
 *   WS 를 놓친 경우를 위해 느린 간격으로 계속 확인하다가 GIVE_UP_MS 에 포기('lost')한다.
 */
import type { PostReportResponse, ReportJobPoll, ServerMessageOf } from '../protocol';
import { getReportJob } from './api';

export const POLL_MS = 1500;
export const SLOW_AFTER_MS = 20_000;
export const SLOW_POLL_MS = 5000;
export const GIVE_UP_MS = 120_000;
const EARLY_MAX = 16;

export type JobOutcome =
  | { status: 'done'; res: PostReportResponse }
  | { status: 'failed' }
  | { status: 'lost' }; // 오래 기다려도 결과를 못 받음(서버에는 처리됐을 수 있다)

type Poll = (jobId: string) => Promise<ReportJobPoll>;

export interface WaitOptions {
  poll?: Poll;
  onSlow?: () => void;
  now?: () => number;
  setTimer?: (fn: () => void, ms: number) => unknown;
  clearTimer?: (id: unknown) => void;
}

const waiters = new Map<string, (o: JobOutcome) => void>();
const early = new Map<string, JobOutcome>();

/** 테스트용: 보관 중인 상태를 비운다 */
export function resetReportJobs(): void { waiters.clear(); early.clear(); }

/** WS 의 report_result 를 넘긴다(어느 방에서 왔든 모듈 하나로 모은다) */
export function deliverReportResult(msg: ServerMessageOf<'report_result'>): void {
  const outcome: JobOutcome = msg.error || !msg.result
    ? { status: 'failed' }
    : { status: 'done', res: { report_id: msg.report_id as number, result: msg.result, is_fallback: msg.is_fallback === true, reward: msg.reward ?? null } };
  const w = waiters.get(msg.job_id);
  if (w) { w(outcome); return; }
  early.set(msg.job_id, outcome); // 아직 202 응답을 못 받은 경우
  if (early.size > EARLY_MAX) early.delete(early.keys().next().value as string);
}

function fromPoll(p: ReportJobPoll): JobOutcome | null {
  if (p.status === 'done') return { status: 'done', res: { report_id: p.report_id, result: p.result, is_fallback: p.is_fallback, reward: p.reward ?? null } };
  if (p.status === 'failed') return { status: 'failed' };
  return null;
}

/** job 하나의 결과를 기다린다. 항상 resolve(거부하지 않는다) */
export function waitForReport(jobId: string, opts: WaitOptions = {}): Promise<JobOutcome> {
  const poll = opts.poll ?? ((id: string) => getReportJob(id));
  const now = opts.now ?? Date.now;
  const setT = opts.setTimer ?? ((fn: () => void, ms: number) => window.setTimeout(fn, ms));
  const clearT = opts.clearTimer ?? ((id: unknown) => window.clearTimeout(id as number));
  const started = now();

  return new Promise<JobOutcome>((resolve) => {
    let timer: unknown;
    let slow = false;
    let settled = false;
    const finish = (o: JobOutcome): void => {
      if (settled) return;
      settled = true;
      clearT(timer);
      waiters.delete(jobId);
      resolve(o);
    };
    const first = early.get(jobId);
    if (first) { early.delete(jobId); finish(first); return; }
    waiters.set(jobId, finish);

    let notFound = 0;
    const tick = async (): Promise<void> => {
      if (settled) return;
      const elapsed = now() - started;
      if (elapsed >= GIVE_UP_MS) { finish({ status: 'lost' }); return; }
      if (!slow && elapsed >= SLOW_AFTER_MS) { slow = true; opts.onSlow?.(); }
      try {
        const out = fromPoll(await poll(jobId));
        if (out) { finish(out); return; }
        notFound = 0;
      } catch (e) {
        // 404 = 내 작업이 아니거나 보관 기간(10분)이 지남. 세 번 연속이면 포기. 네트워크 오류는 계속 시도
        if ((e as { status?: number }).status === 404 && ++notFound >= 3) { finish({ status: 'failed' }); return; }
      }
      if (!settled) timer = setT(() => { void tick(); }, slow ? SLOW_POLL_MS : POLL_MS);
    };
    timer = setT(() => { void tick(); }, POLL_MS);
  });
}

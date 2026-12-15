import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, getReportJob, isAccepted } from './api';
import { deliverReportResult, GIVE_UP_MS, POLL_MS, resetReportJobs, SLOW_AFTER_MS, waitForReport } from './reportJob';
import type { ReportJobPoll, WeatherReportHarnessOutput } from '../protocol';

const RESULT = { weather_mood: 'SUDDEN_RAIN', summary_line: '비가 와요', board_callout: '비', keywords: ['비'], gear_props: ['UMBRELLA'], safety_flag: false } as unknown as WeatherReportHarnessOutput;
const DONE: ReportJobPoll = { status: 'done', report_id: 7, result: RESULT, is_fallback: false, reward: null };

/** 가짜 시계 + 타이머: advance(ms)로 시간을 흘리며 대기 중인 타이머를 순서대로 실행한다 */
function clock() {
  let t = 0;
  let id = 0;
  const timers = new Map<number, { at: number; fn: () => void }>();
  return {
    now: () => t,
    setTimer: (fn: () => void, ms: number) => { timers.set(++id, { at: t + ms, fn }); return id; },
    clearTimer: (i: unknown) => { timers.delete(i as number); },
    async advance(ms: number) {
      const end = t + ms;
      for (;;) {
        const next = [...timers.entries()].filter(([, v]) => v.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        timers.delete(next[0]);
        t = next[1].at;
        next[1].fn();
        await Promise.resolve(); await Promise.resolve(); await Promise.resolve();
      }
      t = end;
    },
  };
}

beforeEach(() => resetReportJobs());

describe('isAccepted', () => {
  it('202 접수(job_id)와 201 결과를 구별한다', () => {
    expect(isAccepted({ job_id: 'a'.repeat(32), position: 3 })).toBe(true);
    expect(isAccepted({ report_id: 1, result: RESULT, is_fallback: false })).toBe(false);
  });
});

describe('waitForReport', () => {
  it('약 1.5초 간격으로 폴링하고 done 이 오면 결과를 돌려준다', async () => {
    const c = clock();
    const poll = vi.fn<(id: string) => Promise<ReportJobPoll>>()
      .mockResolvedValueOnce({ status: 'pending' })
      .mockResolvedValueOnce({ status: 'pending' })
      .mockResolvedValueOnce(DONE);
    const p = waitForReport('j1', { poll, ...c });
    await c.advance(POLL_MS);
    expect(poll).toHaveBeenCalledTimes(1);
    await c.advance(POLL_MS * 2);
    const out = await p;
    expect(poll).toHaveBeenCalledTimes(3);
    expect(out).toEqual({ status: 'done', res: { report_id: 7, result: RESULT, is_fallback: false, reward: null } });
  });

  it('WS report_result 가 먼저 오면 폴링 없이 끝난다', async () => {
    const c = clock();
    const poll = vi.fn<(id: string) => Promise<ReportJobPoll>>().mockResolvedValue({ status: 'pending' });
    const p = waitForReport('j2', { poll, ...c });
    deliverReportResult({ type: 'report_result', job_id: 'j2', result: RESULT, is_fallback: false, reward: null, report_id: 9 });
    expect(await p).toMatchObject({ status: 'done', res: { report_id: 9 } });
    await c.advance(POLL_MS * 3);
    expect(poll).not.toHaveBeenCalled();
  });

  it('202 응답보다 WS 알림이 먼저 도착해도 놓치지 않는다', async () => {
    const c = clock();
    deliverReportResult({ type: 'report_result', job_id: 'early', result: RESULT, is_fallback: true, report_id: 4 });
    expect(await waitForReport('early', { poll: vi.fn(), ...c })).toMatchObject({ status: 'done', res: { is_fallback: true } });
  });

  it('WS 의 정리 실패(error)와 폴링의 failed 는 failed', async () => {
    const c = clock();
    const p = waitForReport('j3', { poll: vi.fn(), ...c });
    deliverReportResult({ type: 'report_result', job_id: 'j3', error: 'failed' });
    expect(await p).toEqual({ status: 'failed' });
    const p2 = waitForReport('j4', { poll: async () => ({ status: 'failed' }), ...c });
    await c.advance(POLL_MS);
    expect(await p2).toEqual({ status: 'failed' });
  });

  it('20초가 지나면 onSlow 를 한 번 부르고 계속 기다리다 2분에 포기(lost)한다', async () => {
    const c = clock();
    const onSlow = vi.fn();
    const poll = vi.fn<(id: string) => Promise<ReportJobPoll>>().mockResolvedValue({ status: 'pending' });
    const p = waitForReport('j5', { poll, onSlow, ...c });
    await c.advance(SLOW_AFTER_MS - 1);
    expect(onSlow).not.toHaveBeenCalled();
    await c.advance(2000);
    expect(onSlow).toHaveBeenCalledTimes(1);
    await c.advance(GIVE_UP_MS);
    expect(await p).toEqual({ status: 'lost' });
    expect(onSlow).toHaveBeenCalledTimes(1);
  });

  it('20초 넘어서 도착한 WS 결과도 받는다', async () => {
    const c = clock();
    const p = waitForReport('j6', { poll: async () => ({ status: 'pending' }), onSlow: vi.fn(), ...c });
    await c.advance(SLOW_AFTER_MS + 3000);
    deliverReportResult({ type: 'report_result', job_id: 'j6', result: RESULT, is_fallback: false, report_id: 1 });
    expect(await p).toMatchObject({ status: 'done' });
  });

  it('네트워크 오류는 계속 시도하고, 404 가 연속 3번이면 failed', async () => {
    const c = clock();
    const poll = vi.fn<(id: string) => Promise<ReportJobPoll>>()
      .mockRejectedValueOnce(new TypeError('network'))
      .mockResolvedValueOnce(DONE);
    const p = waitForReport('j7', { poll, ...c });
    await c.advance(POLL_MS * 2);
    expect(await p).toMatchObject({ status: 'done' });

    const nf = vi.fn(async () => { throw new ApiError(404, { detail: 'job_not_found' }); });
    const p2 = waitForReport('j8', { poll: nf, ...c });
    await c.advance(POLL_MS * 4);
    expect(await p2).toEqual({ status: 'failed' });
    expect(nf).toHaveBeenCalledTimes(3);
  });
});

describe('getReportJob', () => {
  it('세션 헤더를 달고 job_id 를 경로에 넣는다. 404 는 ApiError', async () => {
    vi.stubGlobal('sessionStorage', { getItem: () => 'x', setItem: () => {} });
    const f = vi.fn(async () => new Response(JSON.stringify({ detail: 'job_not_found' }), { status: 404 }));
    await expect(getReportJob('abc', f as unknown as typeof fetch)).rejects.toMatchObject({ status: 404 });
    expect((f.mock.calls[0] as unknown as [string])[0]).toBe('/api/reports/jobs/abc');
    const headers = (f.mock.calls[0] as unknown as [string, RequestInit])[1].headers as Headers;
    expect(headers.get('X-Session-Id')).toBeTruthy();
  });
});

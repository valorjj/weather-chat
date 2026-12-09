import type {
  BoardResponse, CooldownResponse, KmaForecast, PostReportRequest, PostReportResponse,
} from '../protocol';
import { getSessionId } from './session';

export class ApiError extends Error {
  constructor(public status: number, public body: unknown) {
    super(`API error ${status}`);
  }
  /** 429 쿨다운이면 남은 초, 아니면 null */
  get retryAfterSeconds(): number | null {
    if (this.status !== 429) return null;
    // Cloudflare 요청 제한(ADR-027)의 429는 JSON 본문이 없어 body 가 null 이다
    return (this.body as CooldownResponse | null)?.retry_after_seconds ?? null;
  }
}

async function request<T>(path: string, init: RequestInit = {}, fetchImpl: typeof fetch = fetch): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('X-Session-Id', getSessionId());
  const res = await fetchImpl(path, { ...init, headers });
  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, body);
  return body as T;
}

export function postReport(req: PostReportRequest, fetchImpl?: typeof fetch): Promise<PostReportResponse> {
  return request<PostReportResponse>(
    '/api/reports',
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(req) },
    fetchImpl,
  );
}

export function getBoard(fetchImpl?: typeof fetch): Promise<BoardResponse> {
  return request<BoardResponse>('/api/board', {}, fetchImpl);
}

export function getKmaForecast(fetchImpl?: typeof fetch): Promise<KmaForecast> {
  return request<KmaForecast>('/api/kma/forecast', {}, fetchImpl);
}

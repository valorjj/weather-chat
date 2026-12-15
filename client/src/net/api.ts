import type {
  BoardResponse, CooldownResponse, DiaryResponse, KmaForecast, PostReportAccepted, PostReportOutcome, PostReportRequest, ReportJobPoll,
} from '../protocol';
import { getCurrentPlace, type PlacesSummary, type PlacesTable } from './places';
import { ensureCollectionKey } from './collectionKey';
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

/** 202(큐 접수)인가, 201(바로 처리된 결과)인가 */
export function isAccepted(r: PostReportOutcome): r is PostReportAccepted {
  return typeof (r as PostReportAccepted).job_id === 'string';
}

/** 비동기 제보 결과 폴링(WS 알림을 놓쳤을 때). 본인 세션만 — 아니면 404 */
export function getReportJob(jobId: string, fetchImpl?: typeof fetch): Promise<ReportJobPoll> {
  return request<ReportJobPoll>(`/api/reports/jobs/${encodeURIComponent(jobId)}`, {}, fetchImpl);
}

export function postReport(req: PostReportRequest, fetchImpl?: typeof fetch): Promise<PostReportOutcome> {
  const place = getCurrentPlace()?.place.id; // 지금 있는 장소의 지역으로 집계된다. 아직 모르면 서버 기본(강남)
  const body = req.place_id || !place ? req : { ...req, place_id: place };
  return request<PostReportOutcome>(
    '/api/reports',
    // 수집첩 열쇠(ADR-167): 정상 접수된 제보에 보상 소품을 얹어 주는 데 쓴다
    { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Collection-Key': ensureCollectionKey() }, body: JSON.stringify(body) },
    fetchImpl,
  );
}

const regionQuery = (region?: string): string => (region ? `?region=${encodeURIComponent(region)}` : '');

/** region 생략 시 지금 있는 장소의 지역(아직 모르면 서버 기본 강남) */
export function getBoard(fetchImpl?: typeof fetch, region: string | undefined = getCurrentPlace()?.place.region): Promise<BoardResponse> {
  return request<BoardResponse>(`/api/board${regionQuery(region)}`, {}, fetchImpl);
}

/** 오늘의 체감 기록(서버 45초 캐시). region 생략 시 지금 있는 장소의 지역 */
export function getDiary(fetchImpl?: typeof fetch, region: string | undefined = getCurrentPlace()?.place.region): Promise<DiaryResponse> {
  return request<DiaryResponse>(`/api/diary${regionQuery(region)}`, {}, fetchImpl);
}

export function getKmaForecast(fetchImpl?: typeof fetch, region: string | undefined = getCurrentPlace()?.place.region): Promise<KmaForecast> {
  return request<KmaForecast>(`/api/kma/forecast${regionQuery(region)}`, {}, fetchImpl);
}

/** 고르기 화면용 지역·장소 목록 (정적, 5분 캐시) */
export function getPlaces(fetchImpl?: typeof fetch): Promise<PlacesTable> {
  return request<PlacesTable>('/api/places', {}, fetchImpl);
}

/** 사람 있는 장소·지역 분위기 (30초 캐시) */
export function getPlacesSummary(fetchImpl?: typeof fetch): Promise<PlacesSummary> {
  return request<PlacesSummary>('/api/places/summary', {}, fetchImpl);
}

export interface InviteCreated {
  token: string;
  host_key: string;
  expires_at: string;
  expires_in_seconds: number;
  place: { id: string; label: string; region: string };
  capacity: number;
}

/** 초대 방 만들기(ADR-152). 오류: 422 invalid_place·invalid_hours, 429(retryAfterSeconds), 503 too_many_rooms */
export function postInvite(placeId: string, hours: number, fetchImpl?: typeof fetch): Promise<InviteCreated> {
  return request<InviteCreated>(
    '/api/invite',
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ place_id: placeId, hours }) },
    fetchImpl,
  );
}

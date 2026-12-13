/** 수집첩 API (ADR-167). 열쇠는 헤더(X-Collection-Key)로만 보낸다. */
import type { CollectionResponse } from '../protocol';
import { ApiError } from './api';
import { newCollectionKey, peekCollectionKey, saveCollectionKey } from './collectionKey';
import { getSessionId } from './session';

async function call<T>(path: string, init: RequestInit, key: string | null, fetchImpl: typeof fetch): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('X-Session-Id', getSessionId());
  if (key) headers.set('X-Collection-Key', key);
  const res = await fetchImpl(path, { ...init, headers });
  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, body);
  return body as T;
}

/** 수집첩 내용. 열쇠가 없으면(아직 제보한 적 없음) 카탈로그만 오고 빈 수집첩 */
export function getCollection(fetchImpl: typeof fetch = fetch): Promise<CollectionResponse> {
  return call<CollectionResponse>('/api/collection', {}, peekCollectionKey(), fetchImpl);
}

/** 내 코드(수집첩이 아직 없으면 404). 항상 같은 값이고 '새 코드 받기'로만 바뀐다 */
export async function getMyCode(fetchImpl: typeof fetch = fetch): Promise<string> {
  return (await call<{ code: string }>('/api/collection/code', {}, peekCollectionKey(), fetchImpl)).code;
}

/** 새 코드 받기: 옛 코드는 서버에서 바로 쓸 수 없게 된다 */
export async function newMyCode(fetchImpl: typeof fetch = fetch): Promise<string> {
  return (await call<{ code: string }>('/api/collection/code/new', { method: 'POST' }, peekCollectionKey(), fetchImpl)).code;
}

/** 옮기기 코드를 넣어 이 브라우저에 그 수집첩을 이어 붙인다. 새 열쇠는 여기서 만들고 성공했을 때만 기억한다 */
export async function redeemTransferCode(code: string, fetchImpl: typeof fetch = fetch): Promise<void> {
  const key = newCollectionKey();
  await call<{ ok: true }>('/api/collection/redeem', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code, key }),
  }, null, fetchImpl);
  saveCollectionKey(key);
}

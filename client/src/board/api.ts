import { ADMIN_KEY_STORAGE, type Category, type Comment, errorMessage, type Post, type Status } from './model';

export class ApiError extends Error {
  constructor(readonly status: number, readonly detail: unknown, readonly retryAfter: number) {
    super(errorMessage(detail, retryAfter));
  }
}

export function storedKey(): string | null {
  try { return localStorage.getItem(ADMIN_KEY_STORAGE); } catch { return null; }
}
export function storeKey(key: string): void {
  try { localStorage.setItem(ADMIN_KEY_STORAGE, key); } catch { /* 저장 못 하면 이번 방문에만 쓰지 못한다 */ }
}
export function clearKey(): void {
  try { localStorage.removeItem(ADMIN_KEY_STORAGE); } catch { /* 무시 */ }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const key = storedKey();
  if (key) headers['X-Board-Key'] = key;
  const res = await fetch(`/api/feedback${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const data: unknown = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data as { detail?: unknown; retry_after_seconds?: number };
    if (d.detail === 'invalid_admin' && key) { // 오래된·틀린 키는 지우고 일반 방문자로 다시 시도
      clearKey();
      return call<T>(method, path, body);
    }
    throw new ApiError(res.status, d.detail, d.retry_after_seconds ?? 0);
  }
  return data as T;
}

export interface ListQuery { before?: number; category?: Category | null; status?: Status | null }

export const listPosts = (q: ListQuery) => {
  const p = new URLSearchParams({ limit: '20' });
  if (q.before) p.set('before', String(q.before));
  if (q.category) p.set('category', q.category);
  if (q.status) p.set('status', q.status);
  return call<{ posts: Post[]; has_more: boolean; admin: boolean }>('GET', `?${p}`);
};
export const getPost = (id: number) => call<{ post: Post; comments: Comment[]; admin: boolean }>('GET', `/${id}`);
export const createPost = (b: { category: Category; title: string; body: string; nickname: string; password: string; is_secret?: boolean }) =>
  call<{ post: Post }>('POST', '', b);
export const editPost = (id: number, b: { category: Category; title: string; body: string; password: string }) =>
  call<{ post: Post }>('PUT', `/${id}`, b);
export const deletePost = (id: number, password: string) => call<{ ok: true }>('POST', `/${id}/delete`, { password });
export const likePost = (id: number) => call<{ liked: boolean; likes: number }>('POST', `/${id}/like`);
/** 비밀글을 여는 건 쓴 사람의 글 비밀번호. 주소가 아니라 본문으로만 보낸다. */
export const unlockPost = (id: number, password: string) =>
  call<{ post: Post; comments: Comment[]; admin: boolean }>('POST', `/${id}/unlock`, { password });
export const createComment = (id: number, b: { body: string; nickname: string; password: string; parent_id: number | null; post_password?: string }) =>
  call<{ comment: Comment }>('POST', `/${id}/comments`, b);
export const editComment = (id: number, body: string, password: string) =>
  call<{ comment: Comment }>('PUT', `/comments/${id}`, { body, password });
export const deleteComment = (id: number, password: string) => call<{ ok: true }>('POST', `/comments/${id}/delete`, { password });
export const setStatus = (id: number, status: Status) => call<{ status: Status }>('PUT', `/${id}/status`, { status });
export const setHidden = (kind: 'post' | 'comment', id: number, hidden: boolean) =>
  call<{ hidden: boolean }>('PUT', kind === 'post' ? `/${id}/hidden` : `/comments/${id}/hidden`, { hidden });

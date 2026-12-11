/** 건의함(ADR-121) 순수 로직: 분류·상태 이름, 시간 표시, 관리자 키 추출, 댓글 묶기, 오류 문구 */

export const TITLE_MAX = 40;
export const BODY_MAX = 500;
export const COMMENT_MAX = 200;
export const NICK_MAX = 10;
export const ADMIN_KEY_STORAGE = 'wc-board-key';

export type Category = 'feature' | 'inconvenience' | 'bug' | 'design' | 'other';
export type Status = 'received' | 'reviewing' | 'done' | 'hold';

export const CATEGORIES: { key: Category; label: string }[] = [
  { key: 'feature', label: '기능 제안' },
  { key: 'inconvenience', label: '불편해요' },
  { key: 'bug', label: '버그' },
  { key: 'design', label: '디자인' },
  { key: 'other', label: '기타' },
];
export const STATUSES: { key: Status; label: string }[] = [
  { key: 'received', label: '접수됨' },
  { key: 'reviewing', label: '검토 중' },
  { key: 'done', label: '반영됨' },
  { key: 'hold', label: '보류' },
];

export interface Post {
  id: number;
  category: Category;
  title: string;
  body: string;
  nickname: string;
  is_admin: boolean;
  status: Status;
  hidden: boolean;
  deleted: boolean;
  edited: boolean;
  created_at: number;
  likes: number;
  liked: boolean;
  comment_count: number;
  /** 비밀글(ADR-164) */
  is_secret: boolean;
  /** 비밀글인데 이 요청에는 본문이 실려 있지 않다(제목·내용·닉네임이 빈 값) */
  locked: boolean;
}
export interface Comment {
  id: number;
  post_id: number;
  parent_id: number | null;
  body: string;
  nickname: string;
  is_admin: boolean;
  hidden: boolean;
  deleted: boolean;
  edited: boolean;
  created_at: number;
}

export const categoryLabel = (k: string): string => CATEGORIES.find((c) => c.key === k)?.label ?? '기타';
export const statusLabel = (k: string): string => STATUSES.find((s) => s.key === k)?.label ?? '접수됨';

/** '방금', '3분 전', '2시간 전', '4일 전', 그 뒤는 날짜 */
export function relativeTime(createdSec: number, nowSec: number): string {
  const d = Math.max(0, nowSec - createdSec);
  if (d < 60) return '방금';
  if (d < 3600) return `${Math.floor(d / 60)}분 전`;
  if (d < 86400) return `${Math.floor(d / 3600)}시간 전`;
  if (d < 86400 * 7) return `${Math.floor(d / 86400)}일 전`;
  const t = new Date(createdSec * 1000);
  return `${t.getMonth() + 1}월 ${t.getDate()}일`;
}

/** `#key=<값>` 에서 관리자 키를 꺼낸다. 모양이 맞지 않으면 null (32~128자 영숫자·-_) */
export function parseAdminKey(hash: string): string | null {
  const m = /^#key=([A-Za-z0-9_-]{32,128})$/.exec(hash);
  return m ? m[1]! : null;
}

export const isPassword = (s: string): boolean => /^\d{4}$/.test(s);

/** 글 입력 검사: 문제가 있으면 안내 문구, 없으면 null. 서버가 최종 판정한다. */
export function validatePost(f: { title: string; body: string; password: string }): string | null {
  const title = f.title.trim();
  const body = f.body.trim();
  if (!title) return '제목을 적어 주세요.';
  if (title.length > TITLE_MAX) return `제목은 ${TITLE_MAX}자까지예요.`;
  if (!body) return '내용을 적어 주세요.';
  if (body.length > BODY_MAX) return `내용은 ${BODY_MAX}자까지예요.`;
  if (!isPassword(f.password)) return '비밀번호는 숫자 4자리예요.';
  return null;
}

export function validateComment(f: { body: string; password: string }): string | null {
  const body = f.body.trim();
  if (!body) return '댓글을 적어 주세요.';
  if (body.length > COMMENT_MAX) return `댓글은 ${COMMENT_MAX}자까지예요.`;
  if (!isPassword(f.password)) return '비밀번호는 숫자 4자리예요.';
  return null;
}

/** 댓글(평면 목록)을 최상위 + 그 대댓글(1단계)로 묶는다. 부모가 없는 대댓글은 최상위로 올린다. */
export function groupComments(list: Comment[]): { top: Comment; replies: Comment[] }[] {
  const ids = new Set(list.filter((c) => c.parent_id === null).map((c) => c.id));
  const tops = list.filter((c) => c.parent_id === null || !ids.has(c.parent_id));
  return tops.map((top) => ({ top, replies: list.filter((c) => c.parent_id === top.id) }));
}

/** 서버 오류 코드 → 사용자 문구 */
export function errorMessage(detail: unknown, retryAfter = 0): string {
  const wait = retryAfter >= 120 ? `${Math.ceil(retryAfter / 60)}분` : `${Math.max(1, retryAfter)}초`;
  const d = typeof detail === 'string' ? detail : '';
  if (d === 'rate_limited') return `너무 자주 올리고 있어요. ${wait} 뒤에 다시 해 주세요.`;
  if (d === 'too_many_attempts') return `틀린 시도가 많아 잠시 막혔어요. ${wait} 뒤에 다시 해 주세요.`;
  if (d === 'wrong_password') return '비밀번호가 맞지 않아요.';
  if (d.startsWith('banned_')) return '쓸 수 없는 표현이나 연락처·링크가 들어 있어요.';
  if (d === 'reserved_nickname') return "'관리자'·'운영자'는 닉네임으로 쓸 수 없어요.";
  if (d === 'invalid_nickname') return '닉네임에 #은 쓸 수 없어요.';
  if (d.startsWith('empty_')) return '비어 있는 칸이 있어요.';
  if (d === 'not_found' || d === 'deleted') return '이미 지워졌거나 없는 글이에요.';
  if (d === 'secret_locked') return '비밀글은 쓴 사람만 댓글을 달 수 있어요.';
  if (d === 'secret_no_like') return '비밀글에는 공감을 누를 수 없어요.';
  if (d === 'invalid_parent') return '이 댓글에는 답글을 달 수 없어요.';
  if (d === 'invalid_admin' || d === 'admin_only') return '관리자 권한이 없어요.';
  return '입력을 확인하고 잠시 뒤에 다시 해 주세요.';
}

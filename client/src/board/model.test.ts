import { describe, expect, it } from 'vitest';
import {
  type Comment,
  errorMessage,
  groupComments,
  parseAdminKey,
  relativeTime,
  validateComment,
  validatePost,
} from './model';

const KEY = 'a1'.repeat(32);

describe('parseAdminKey', () => {
  it('#key=값 만 받는다', () => {
    expect(parseAdminKey(`#key=${KEY}`)).toBe(KEY);
    expect(parseAdminKey('')).toBeNull();
    expect(parseAdminKey('#admin')).toBeNull();
    expect(parseAdminKey('#key=short')).toBeNull();
    expect(parseAdminKey(`#key=${KEY}&x=1`)).toBeNull();
    expect(parseAdminKey(`#key=<script>${KEY}`)).toBeNull();
  });
});

describe('relativeTime', () => {
  const now = 1_800_000_000;
  it('단위별', () => {
    expect(relativeTime(now - 10, now)).toBe('방금');
    expect(relativeTime(now - 180, now)).toBe('3분 전');
    expect(relativeTime(now - 7200, now)).toBe('2시간 전');
    expect(relativeTime(now - 86400 * 3, now)).toBe('3일 전');
    expect(relativeTime(now - 86400 * 30, now)).toMatch(/월 .*일$/);
    expect(relativeTime(now + 100, now)).toBe('방금');
  });
});

describe('validate', () => {
  const ok = { title: '제목', body: '내용', password: '1234' };
  it('통과', () => expect(validatePost(ok)).toBeNull());
  it('제목·내용·비밀번호', () => {
    expect(validatePost({ ...ok, title: ' ' })).toMatch(/제목/);
    expect(validatePost({ ...ok, title: '가'.repeat(41) })).toMatch(/40자/);
    expect(validatePost({ ...ok, body: '가'.repeat(501) })).toMatch(/500자/);
    expect(validatePost({ ...ok, password: '12a4' })).toMatch(/4자리/);
    expect(validatePost({ ...ok, title: '가'.repeat(40), body: '나'.repeat(500) })).toBeNull();
  });
  it('댓글 200자', () => {
    expect(validateComment({ body: '가'.repeat(200), password: '1234' })).toBeNull();
    expect(validateComment({ body: '가'.repeat(201), password: '1234' })).toMatch(/200자/);
  });
});

describe('groupComments', () => {
  const c = (id: number, parent_id: number | null): Comment => ({
    id, post_id: 1, parent_id, body: 'x', nickname: 'n', is_admin: false, hidden: false, deleted: false, edited: false, created_at: id,
  });
  it('대댓글을 부모 아래로 묶는다', () => {
    const g = groupComments([c(1, null), c(2, 1), c(3, null), c(4, 1)]);
    expect(g.map((x) => [x.top.id, x.replies.map((r) => r.id)])).toEqual([[1, [2, 4]], [3, []]]);
  });
  it('부모가 없는 답글은 최상위로', () => {
    expect(groupComments([c(5, 99)]).map((x) => x.top.id)).toEqual([5]);
  });
});

describe('errorMessage', () => {
  it('코드별 문구', () => {
    expect(errorMessage('rate_limited', 30)).toContain('30초');
    expect(errorMessage('too_many_attempts', 3000)).toContain('50분');
    expect(errorMessage('wrong_password')).toContain('비밀번호');
    expect(errorMessage('secret_locked')).toContain('비밀글');
    expect(errorMessage('secret_no_like')).toContain('공감');
    expect(errorMessage('banned_title')).toContain('표현');
    expect(errorMessage([{ type: 'x' }])).toContain('확인');
  });
});

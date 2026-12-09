import { describe, expect, it } from 'vitest';
import {
  LAST_NICK_KEY, SESSION_NICK_KEY, forgetSessionNickname, nicknameError, planStart, rememberNickname, stripTag,
} from './nickname';

class FakeStorage {
  m = new Map<string, string>();
  getItem(k: string) { return this.m.get(k) ?? null; }
  setItem(k: string, v: string) { this.m.set(k, v); }
  removeItem(k: string) { this.m.delete(k); }
}

const broken = {
  getItem() { throw new Error('denied'); },
  setItem() { throw new Error('denied'); },
  removeItem() { throw new Error('denied'); },
};

describe('nickname memory (ADR-022)', () => {
  it('remember writes to both stores', () => {
    const session = new FakeStorage();
    const local = new FakeStorage();
    rememberNickname('토리', { session, local });
    expect(session.m.get(SESSION_NICK_KEY)).toBe('토리');
    expect(local.m.get(LAST_NICK_KEY)).toBe('토리');
  });

  it('auto-joins when the session has a nickname', () => {
    const session = new FakeStorage();
    const local = new FakeStorage();
    session.setItem(SESSION_NICK_KEY, '토리');
    local.setItem(LAST_NICK_KEY, '다른이');
    expect(planStart({ session, local })).toEqual({ autoJoin: '토리', prefill: '토리' });
  });

  it('shows the modal prefilled with the last nickname for a new tab', () => {
    const local = new FakeStorage();
    local.setItem(LAST_NICK_KEY, '다른이');
    expect(planStart({ session: new FakeStorage(), local })).toEqual({ autoJoin: null, prefill: '다른이' });
    expect(planStart({ session: new FakeStorage(), local: new FakeStorage() })).toEqual({ autoJoin: null, prefill: '' });
  });

  it('ignores blank stored values', () => {
    const session = new FakeStorage();
    session.setItem(SESSION_NICK_KEY, '   ');
    expect(planStart({ session, local: new FakeStorage() }).autoJoin).toBeNull();
  });

  it('forget clears only the session nickname', () => {
    const session = new FakeStorage();
    const local = new FakeStorage();
    rememberNickname('토리', { session, local });
    forgetSessionNickname({ session });
    expect(planStart({ session, local })).toEqual({ autoJoin: null, prefill: '토리' });
  });

  it('falls back to the modal when storage throws or is missing', () => {
    expect(planStart({ session: broken, local: broken })).toEqual({ autoJoin: null, prefill: '' });
    expect(planStart({ session: undefined, local: undefined })).toEqual({ autoJoin: null, prefill: '' });
    expect(() => rememberNickname('토리', { session: broken, local: broken })).not.toThrow();
    expect(() => forgetSessionNickname({ session: broken })).not.toThrow();
  });
});

describe('nickname tag (ADR-029)', () => {
  it('stripTag removes the server tag only', () => {
    expect(stripTag('비오는날#3f2a')).toBe('비오는날');
    expect(stripTag('민수')).toBe('민수');
  });

  it('remember stores the input nickname even if given the display name', () => {
    const session = new FakeStorage();
    const local = new FakeStorage();
    rememberNickname('토리#ab12', { session, local });
    expect(session.m.get(SESSION_NICK_KEY)).toBe('토리');
    expect(local.m.get(LAST_NICK_KEY)).toBe('토리');
    expect(planStart({ session, local }).autoJoin).toBe('토리');
  });

  it('rejects # and enforces 1~10 chars', () => {
    expect(nicknameError('a#1234')).toContain('#');
    expect(nicknameError('')).not.toBeNull();
    expect(nicknameError('가'.repeat(11))).not.toBeNull();
    expect(nicknameError('가'.repeat(10))).toBeNull();
  });
});

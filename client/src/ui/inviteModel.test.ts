import { describe, expect, it } from 'vitest';
import { isTerminalError } from '../net/ws';
import {
  INVITE_NOTES, WIDEST_REMAINING, canKick, closedText, createErrorText, expiringNotice, formatRemaining, formatWait, hostCommandErrorText,
  inviteLink, loadHostKey, parseInviteUrl, rejectText, roomStateOf, saveHostKey, secondsLeft,
} from './inviteModel';

const TOKEN = 'AbCdEfGhIjKlMnOpQrStUv';

function memStore(): Pick<Storage, 'getItem' | 'setItem'> & { raw: Record<string, string> } {
  const raw: Record<string, string> = {};
  return { raw, getItem: (k) => raw[k] ?? null, setItem: (k, v) => { raw[k] = v; } };
}

describe('parseInviteUrl', () => {
  it('토큰을 꺼내고 invite 만 뺀 주소를 준다', () => {
    const r = parseInviteUrl(`https://x.test/?invite=${TOKEN}`);
    expect(r).toEqual({ present: true, token: TOKEN, clean: '/' });
  });
  it('다른 쿼리·해시는 남긴다', () => {
    expect(parseInviteUrl(`https://x.test/?p=stn-yeoksam&invite=${TOKEN}#a`).clean).toBe('/?p=stn-yeoksam#a');
  });
  it('invite 가 없으면 present=false', () => {
    expect(parseInviteUrl('https://x.test/?p=a')).toEqual({ present: false, token: null, clean: '/?p=a' });
  });
  it('모양이 이상한 값은 present 이지만 token 은 null (그래도 주소에서는 지운다)', () => {
    for (const bad of ['', 'short', 'a'.repeat(65), 'has space aaaaaaaaaaaaaaaa', 'ab/cd%2Fxxxxxxxxxxxxxx']) {
      const r = parseInviteUrl(`https://x.test/?invite=${encodeURIComponent(bad)}`);
      expect(r.present).toBe(true);
      expect(r.token).toBeNull();
      expect(r.clean).toBe('/');
    }
  });
  it('주소를 못 읽으면 안전한 기본값', () => {
    expect(parseInviteUrl('::not a url')).toEqual({ present: false, token: null, clean: '/' });
  });
  it('링크에는 토큰만 들어간다', () => {
    expect(inviteLink('https://w.test', TOKEN)).toBe(`https://w.test/?invite=${TOKEN}`);
  });
});

describe('방장 키 보관', () => {
  it('토큰별로 저장하고 불러온다', () => {
    const s = memStore();
    saveHostKey('t1', 'k1', 10_000, s, 0);
    saveHostKey('t2', 'k2', 10_000, s, 0);
    expect(loadHostKey('t1', s, 1)).toBe('k1');
    expect(loadHostKey('t2', s, 1)).toBe('k2');
    expect(loadHostKey('t3', s, 1)).toBeNull();
  });
  it('만료된 키는 주지 않고, 다음 저장 때 지운다', () => {
    const s = memStore();
    saveHostKey('old', 'k', 100, s, 0);
    expect(loadHostKey('old', s, 101)).toBeNull();
    saveHostKey('new', 'k2', 1_000_000, s, 200);
    expect(Object.keys(JSON.parse(s.raw['wc:inviteHosts']))).toEqual(['new']);
  });
  it('최대 10개만 둔다', () => {
    const s = memStore();
    for (let i = 0; i < 12; i++) saveHostKey(`t${i}`, `k${i}`, 1_000_000, s, 0);
    expect(Object.keys(JSON.parse(s.raw['wc:inviteHosts']))).toHaveLength(10);
    expect(loadHostKey('t11', s, 1)).toBe('k11');
    expect(loadHostKey('t0', s, 1)).toBeNull();
  });
  it('망가진 저장값·저장소 없음에도 죽지 않는다', () => {
    const s = memStore();
    s.raw['wc:inviteHosts'] = '{{{';
    expect(loadHostKey('t', s, 0)).toBeNull();
    s.raw['wc:inviteHosts'] = '[1]';
    expect(loadHostKey('t', s, 0)).toBeNull();
    expect(loadHostKey('t', undefined, 0)).toBeNull();
    expect(() => saveHostKey('t', 'k', 5, undefined, 0)).not.toThrow();
  });
  it('방장 키는 링크 문자열에 섞이지 않는다', () => {
    const s = memStore();
    saveHostKey(TOKEN, 'SECRET_HOST_KEY', 10_000, s, 0);
    expect(inviteLink('https://w.test', TOKEN)).not.toContain('SECRET_HOST_KEY');
  });
});

describe('남은 시간', () => {
  const exp = '2026-12-11T12:00:00Z';
  const at = (iso: string): number => Date.parse(iso);
  it('초 단위로 올림하고 0 아래로 내려가지 않는다', () => {
    expect(secondsLeft(exp, at('2026-12-11T11:59:00Z'))).toBe(60);
    expect(secondsLeft(exp, at('2026-12-11T11:59:59.200Z'))).toBe(1);
    expect(secondsLeft(exp, at('2026-12-11T12:00:01Z'))).toBe(0);
    expect(secondsLeft('엉터리', 0)).toBe(0);
  });
  it('표시 형식', () => {
    expect(formatRemaining(12 * 3600)).toBe('12:00:00');
    expect(formatRemaining(3 * 3600 + 5)).toBe('3:00:05');
    expect(formatRemaining(3599)).toBe('59:59');
    expect(formatRemaining(65)).toBe('1:05');
    expect(formatRemaining(-3)).toBe('0:00');
    expect(WIDEST_REMAINING).toBe('12:00:00');
  });
  it('만료 임박 안내는 올림한 분', () => {
    expect(expiringNotice(300)).toContain('5분');
    expect(expiringNotice(61)).toContain('2분');
    expect(expiringNotice(1)).toContain('1분');
  });
  it('기다릴 시간 표현', () => {
    expect(formatWait(30)).toBe('30초');
    expect(formatWait(61)).toBe('2분');
    expect(formatWait(3600)).toBe('1시간');
    expect(formatWait(3600 + 61)).toBe('1시간 2분');
    expect(formatWait(0)).toBe('1초');
  });
});

describe('거절 사유 → 문구', () => {
  it('서버 코드 5개 모두 안내가 있다', () => {
    for (const c of ['invite_not_found', 'invite_expired', 'invite_closed', 'invite_kicked', 'invite_full']) {
      expect(rejectText(c)).toBeTruthy();
      expect(isTerminalError(c)).toBe(true); // 재접속하지 않는다
    }
    expect(new Set(['invite_not_found', 'invite_expired', 'invite_closed', 'invite_kicked', 'invite_full'].map(rejectText)).size).toBe(5);
  });
  it('초대 방 코드가 아니면 null', () => {
    expect(rejectText('room_full')).toBeNull();
    expect(rejectText('invalid_nickname')).toBeNull();
  });
  it('방 종료 사유', () => {
    expect(closedText('expired')).toContain('시간');
    expect(closedText('closed_by_host')).toContain('방장');
  });
  it('방 만들기 오류: 429 는 남은 시간, 503, 422, 그 밖', () => {
    expect(createErrorText(429, 1800)).toContain('30분');
    expect(createErrorText(429, null)).toContain('잠시');
    expect(createErrorText(503, null)).toContain('너무 많아요');
    expect(createErrorText(422, null)).toContain('다시 골라');
    expect(createErrorText(500, null)).toContain('만들지 못했어요');
  });
  it('방장 명령 오류', () => {
    expect(hostCommandErrorText('not_host')).toBeTruthy();
    expect(hostCommandErrorText('invalid_target')).toBeTruthy();
    expect(hostCommandErrorText('replaced')).toBeNull();
  });
});

describe('방장 판단', () => {
  const host = roomStateOf({ expires_at: '2026-12-11T12:00:00Z', is_host: true });
  const guest = roomStateOf({ expires_at: '2026-12-11T12:00:00Z', is_host: false });
  it('welcome.invite 에서 방 상태를 만든다', () => {
    expect(roomStateOf(undefined)).toBeNull();
    expect(host).toEqual({ expiresAtMs: Date.parse('2026-12-11T12:00:00Z'), isHost: true });
    expect(guest?.isHost).toBe(false);
    expect(roomStateOf({ expires_at: 'x', is_host: 'yes' as unknown as boolean })?.isHost).toBe(false);
  });
  it('방장만, 나 자신이 아닌 상대에게만 내보내기를 물을 수 있다', () => {
    expect(canKick(host, 'other', 'me')).toBe(true);
    expect(canKick(host, 'me', 'me')).toBe(false);
    expect(canKick(guest, 'other', 'me')).toBe(false);
    expect(canKick(null, 'other', 'me')).toBe(false);
  });
});

describe('안내 문구(ADR-160)', () => {
  const all = INVITE_NOTES.join(' ');
  it('핵심 사실을 정직하게 말한다', () => {
    expect(all).toContain('익명 수다방');
    expect(all).toContain('서버에 남지 않아요');
    expect(all).toContain('캡처는 막을 수 없어요');
    expect(all).toContain('집계');
    expect(all).toContain('재시작');
  });
  it("'비밀' 같은 표현은 쓰지 않는다", () => {
    expect(all).not.toMatch(/비밀|기밀|회사 비밀/);
  });
});

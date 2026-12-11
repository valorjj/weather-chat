import { describe, expect, it } from 'vitest';
import { captureInviteFromUrl, takePendingInvite } from './inviteEntry';

const TOKEN = 'AbCdEfGhIjKlMnOpQrStUv';

function fakeWin(href: string) {
  const calls: string[] = [];
  const win = { location: { href }, history: { state: null, replaceState: (_s: unknown, _t: string, url: string) => { calls.push(url); } } };
  return { win: win as unknown as Pick<Window, 'location' | 'history'>, calls };
}

describe('captureInviteFromUrl', () => {
  it('토큰을 메모리로 옮기고 주소창에서는 즉시 지운다(한 번만 꺼낼 수 있다)', () => {
    const { win, calls } = fakeWin(`https://x.test/?invite=${TOKEN}`);
    captureInviteFromUrl(win);
    expect(calls).toEqual(['/']);
    expect(takePendingInvite()).toEqual({ token: TOKEN });
    expect(takePendingInvite()).toBeNull();
  });
  it('이상한 값도 주소에서는 지우고 token=null 로 넘긴다', () => {
    const { win, calls } = fakeWin('https://x.test/?invite=bad&p=a');
    captureInviteFromUrl(win);
    expect(calls).toEqual(['/?p=a']);
    expect(takePendingInvite()).toEqual({ token: null });
  });
  it('invite 가 없으면 아무것도 하지 않는다', () => {
    const { win, calls } = fakeWin('https://x.test/?p=a');
    captureInviteFromUrl(win);
    expect(calls).toEqual([]);
    expect(takePendingInvite()).toBeNull();
  });
});

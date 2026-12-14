import { describe, expect, it, vi } from 'vitest';
import { RoomSocket } from './ws';

class FakeWS {
  static OPEN = 1;
  readyState = 1;
  sent: string[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((e: { data: string }) => void) | null = null;
  onclose: (() => void) | null = null;
  send(s: string) { this.sent.push(s); }
  close() { this.onclose?.(); }
}
const outfit = { hair: null, top: 'top_padding', bottom: null, hat: 'hat_beanie', face: null, bag: null };

describe('RoomSocket outfit (ADR-073, 서버 지원은 다음 단계)', () => {
  vi.stubGlobal('WebSocket', FakeWS);

  it('join에 outfit을 싣고, 없으면 필드를 생략한다', () => {
    const a = new FakeWS();
    const rs = new RoomSocket({ sessionId: 's', nickname: 'n', character: 'm', outfit, url: 'ws://x', createSocket: () => a as unknown as WebSocket });
    rs.connect(); a.onopen?.();
    expect(JSON.parse(a.sent[0]!)).toMatchObject({ type: 'join', outfit });
    const b = new FakeWS();
    const rs2 = new RoomSocket({ sessionId: 's', nickname: 'n', character: 'm', url: 'ws://x', createSocket: () => b as unknown as WebSocket });
    rs2.connect(); b.onopen?.();
    expect(JSON.parse(b.sent[0]!)).not.toHaveProperty('outfit');
  });

  it('appearance 메시지에 kind·color와 함께 outfit을 보내고, 재접속 join도 새 옷차림을 쓴다', () => {
    const socks: FakeWS[] = [];
    const rs = new RoomSocket({
      sessionId: 's', nickname: 'n', character: 'm', url: 'ws://x',
      createSocket: () => { const w = new FakeWS(); socks.push(w); return w as unknown as WebSocket; },
      setTimer: (fn) => { fn(); return 0; },
    });
    rs.connect(); socks[0]!.onopen?.();
    expect(rs.send({ type: 'appearance', kind: 'f', color: 2, outfit })).toBe(true);
    expect(JSON.parse(socks[0]!.sent[1]!)).toEqual({ type: 'appearance', kind: 'f', color: 2, outfit });
    rs.setAppearance('f', 2, outfit);
    socks[0]!.onclose?.(); socks[1]!.onopen?.();
    expect(JSON.parse(socks[1]!.sent[0]!)).toMatchObject({ type: 'join', character: 'f', color: 2, outfit });
  });
});

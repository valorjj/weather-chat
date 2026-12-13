import { describe, expect, it, vi } from 'vitest';
import { getBoard, postReport } from './api';
import { getSessionId } from './session';
import { backoffDelay, MAX_RECONNECTS, RoomSocket } from './ws';

class FakeStorage {
  m = new Map<string, string>();
  getItem(k: string) { return this.m.get(k) ?? null; }
  setItem(k: string, v: string) { this.m.set(k, v); }
}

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

describe('session', () => {
  it('creates a UUID once and reuses it', () => {
    const s = new FakeStorage();
    const a = getSessionId(s);
    expect(a).toMatch(/^[0-9a-f-]{36}$/);
    expect(getSessionId(s)).toBe(a);
  });
});

describe('api', () => {
  it('attaches X-Session-Id', async () => {
    vi.stubGlobal('sessionStorage', new FakeStorage());
    const f = vi.fn(async () => new Response(JSON.stringify({ ok: 1 }), { status: 200 }));
    await getBoard(f as unknown as typeof fetch);
    const headers = (f.mock.calls[0] as unknown as [string, RequestInit])[1].headers as Headers;
    expect(headers.get('X-Session-Id')).toMatch(/^[0-9a-f-]{36}$/);
  });

  it('exposes cooldown retry seconds on 429', async () => {
    vi.stubGlobal('sessionStorage', new FakeStorage());
    const f = vi.fn(async () => new Response(JSON.stringify({ detail: 'cooldown', retry_after_seconds: 42 }), { status: 429 }));
    await expect(postReport({ nickname: 'a', location_hint: '', text: 'x' }, f as unknown as typeof fetch))
      .rejects.toMatchObject({ status: 429, retryAfterSeconds: 42 });
  });

  it('handles a non-JSON 429 from Cloudflare rate limiting', async () => {
    vi.stubGlobal('sessionStorage', new FakeStorage());
    const f = vi.fn(async () => new Response('<html>rate limited</html>', { status: 429 }));
    await expect(postReport({ nickname: 'a', location_hint: '', text: 'x' }, f as unknown as typeof fetch))
      .rejects.toMatchObject({ status: 429, retryAfterSeconds: null });
  });
});

describe('RoomSocket', () => {
  vi.stubGlobal('WebSocket', FakeWS);

  it('join 에 소품은 열쇠와 함께일 때만 싣는다(ADR-167)', () => {
    const mk = (extra: object) => {
      const sock = new FakeWS();
      const rs = new RoomSocket({ sessionId: 'sid', nickname: 'n', character: 'm', url: 'ws://x', createSocket: () => sock as unknown as WebSocket, ...extra });
      rs.connect(); sock.onopen?.();
      return JSON.parse(sock.sent[0]!);
    };
    expect(mk({ trinket: 'coffee', collectionKey: 'k'.repeat(43) })).toMatchObject({ trinket: 'coffee', collection_key: 'k'.repeat(43) });
    expect(mk({ trinket: 'coffee' })).not.toHaveProperty('trinket');
    expect(mk({ trinket: null, collectionKey: 'k' })).not.toHaveProperty('trinket');
    expect(mk({ trinket: null, collectionKey: 'k'.repeat(43) })).toMatchObject({ collection_key: 'k'.repeat(43) }); // 쪽지: 소품 없이도 열쇠는 보낸다
    expect(mk({})).not.toHaveProperty('collection_key');
  });

  it('sends join on open and dispatches by type', () => {
    const sock = new FakeWS();
    const rs = new RoomSocket({ sessionId: 'sid', nickname: 'nick', character: 'f', url: 'ws://x', createSocket: () => sock as unknown as WebSocket });
    const got = vi.fn();
    rs.on('player_left', got);
    rs.connect();
    sock.onopen?.();
    expect(JSON.parse(sock.sent[0]!)).toEqual({ type: 'join', session_id: 'sid', nickname: 'nick', character: 'f' });
    sock.onmessage?.({ data: JSON.stringify({ type: 'player_left', session_id: 'z' }) });
    expect(got).toHaveBeenCalledWith({ type: 'player_left', session_id: 'z' });
  });

  it('sends color in join only when set, and appearance reconnects with the new look', () => {
    const socks: FakeWS[] = [];
    const rs = new RoomSocket({
      sessionId: 'sid', nickname: 'n', character: 'm', color: 3, url: 'ws://x',
      createSocket: () => { const s = new FakeWS(); socks.push(s); return s as unknown as WebSocket; },
      setTimer: (fn) => { fn(); return 0; },
    });
    rs.connect();
    socks[0]!.onopen?.();
    expect(JSON.parse(socks[0]!.sent[0]!)).toMatchObject({ type: 'join', character: 'm', color: 3 });
    rs.setAppearance('f', 6);
    socks[0]!.onclose?.();
    socks[1]!.onopen?.();
    expect(JSON.parse(socks[1]!.sent[0]!)).toMatchObject({ type: 'join', character: 'f', color: 6 });
  });

  it('reconnects with exponential backoff, max 5 times', () => {
    const delays: number[] = [];
    const socks: FakeWS[] = [];
    const rs = new RoomSocket({
      sessionId: 's', nickname: 'n', character: 'm', url: 'ws://x',
      createSocket: () => { const s = new FakeWS(); socks.push(s); return s as unknown as WebSocket; },
      setTimer: (fn, ms) => { delays.push(ms); fn(); return 0; },
    });
    rs.connect();
    socks[0]!.onclose?.();
    // 매 시도가 즉시 실패
    for (let i = 1; i < socks.length; i++) socks[i]!.onclose?.();
    expect(delays).toEqual([500, 1000, 2000, 4000, 8000]);
    expect(delays).toHaveLength(MAX_RECONNECTS);
    expect(backoffDelay(0)).toBe(500);
  });

  it('does not reconnect after error replaced', () => {
    const socks: FakeWS[] = [];
    const timer = vi.fn();
    const rs = new RoomSocket({
      sessionId: 's', nickname: 'n', character: 'm', url: 'ws://x',
      createSocket: () => { const s = new FakeWS(); socks.push(s); return s as unknown as WebSocket; },
      setTimer: timer,
    });
    rs.connect();
    socks[0]!.onmessage?.({ data: JSON.stringify({ type: 'error', code: 'replaced', message: '' }) });
    socks[0]!.onclose?.();
    expect(timer).not.toHaveBeenCalled();
  });
});

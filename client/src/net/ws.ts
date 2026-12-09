import type { CharacterKind, ClientMessage, ServerMessage, ServerMessageOf, ServerMessageType } from '../protocol';

export const MAX_RECONNECTS = 5;
export const BASE_BACKOFF_MS = 500;

/** 재접속 대기(ms): 500, 1000, 2000, 4000, 8000 */
export function backoffDelay(attempt: number): number {
  return BASE_BACKOFF_MS * 2 ** attempt;
}

type Handler<T extends ServerMessageType> = (msg: ServerMessageOf<T>) => void;

export interface RoomSocketOptions {
  sessionId: string;
  nickname: string;
  character: CharacterKind;
  /** 옷 색 0~7. 없으면 서버가 자동(닉네임 태그) */
  color?: number | null;
  url?: string;
  /** 테스트용 주입 */
  createSocket?: (url: string) => WebSocket;
  setTimer?: (fn: () => void, ms: number) => unknown;
}

export class RoomSocket {
  private ws: WebSocket | null = null;
  private attempts = 0;
  private closedByUser = false;
  private handlers = new Map<ServerMessageType, Set<(m: never) => void>>();
  private openListeners = new Set<() => void>();
  private closeListeners = new Set<(final: boolean) => void>();

  constructor(private opts: RoomSocketOptions) {}

  connect(): void {
    this.closedByUser = false;
    const url = this.opts.url ?? defaultUrl();
    const ws = (this.opts.createSocket ?? ((u) => new WebSocket(u)))(url);
    this.ws = ws;
    ws.onopen = () => {
      this.attempts = 0;
      this.send({ type: 'join', session_id: this.opts.sessionId, nickname: this.opts.nickname, character: this.opts.character, ...(this.opts.color != null ? { color: this.opts.color } : {}) });
      this.openListeners.forEach((fn) => fn());
    };
    ws.onmessage = (ev) => {
      let msg: ServerMessage;
      try {
        msg = JSON.parse(String(ev.data)) as ServerMessage;
      } catch {
        return;
      }
      // 다른 탭이 같은 세션으로 접속해 밀려난 경우 재접속하지 않는다
      if (msg.type === 'error' && (msg.code === 'replaced' || msg.code === 'room_full')) {
        this.closedByUser = true;
      }
      this.handlers.get(msg.type)?.forEach((fn) => fn(msg as never));
    };
    ws.onclose = () => {
      this.ws = null;
      if (this.closedByUser || this.attempts >= MAX_RECONNECTS) {
        this.closeListeners.forEach((fn) => fn(true));
        return;
      }
      const delay = backoffDelay(this.attempts++);
      this.closeListeners.forEach((fn) => fn(false));
      (this.opts.setTimer ?? ((f, ms) => setTimeout(f, ms)))(() => this.connect(), delay);
    };
  }

  on<T extends ServerMessageType>(type: T, handler: Handler<T>): () => void {
    let set = this.handlers.get(type);
    if (!set) this.handlers.set(type, (set = new Set()));
    set.add(handler as (m: never) => void);
    return () => set.delete(handler as (m: never) => void);
  }

  /** 재접속 때 다시 보낼 join 값을 현재 외형으로 맞춘다(서버가 재시작해 상태를 잃은 경우 대비) */
  setAppearance(character: CharacterKind, color: number): void {
    this.opts.character = character;
    this.opts.color = color;
  }

  onOpen(fn: () => void): void { this.openListeners.add(fn); }
  /** final=true면 재접속을 포기한 것 */
  onClose(fn: (final: boolean) => void): void { this.closeListeners.add(fn); }

  send(msg: ClientMessage): boolean {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(msg));
      return true;
    }
    return false;
  }

  close(): void {
    this.closedByUser = true;
    this.ws?.close();
  }
}

function defaultUrl(): string {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  return `${proto}://${location.host}/ws/room`;
}

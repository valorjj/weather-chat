import type { CharacterKind, ClientMessage, Outfit, ServerMessage, ServerMessageOf, ServerMessageType } from '../protocol';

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
  /** 꾸미기 옷차림(ADR-073). 서버 지원은 다음 단계 — 지금 서버는 읽지 않고 무시한다 */
  outfit?: Outfit | null;
  /** 들어갈 장소(ADR-080). 없으면 서버가 강남 광장으로 */
  placeId?: string | null;
  /** 초대 방 토큰(ADR-152). 있으면 placeId 는 서버가 무시한다. 메모리에만 둔다 */
  invite?: string | null;
  /** 방장 증명 키. 방을 만든 브라우저에서만 있다 */
  hostKey?: string | null;
  /** 들고 다니는 소품(ADR-167). 서버가 collectionKey 로 소유를 확인한다. 초대 방에서는 서버가 비운다.
   *  collectionKey 는 소품이 없어도 보낸다(내 쪽지·공감 소식을 알아보는 용도, ADR-168) */
  trinket?: string | null;
  collectionKey?: string | null;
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
      this.send({ type: 'join', session_id: this.opts.sessionId, nickname: this.opts.nickname, character: this.opts.character, ...(this.opts.color != null ? { color: this.opts.color } : {}), ...(this.opts.outfit ? { outfit: this.opts.outfit } : {}), ...(this.opts.placeId ? { place_id: this.opts.placeId } : {}), ...(this.opts.collectionKey ? { collection_key: this.opts.collectionKey, ...(this.opts.trinket ? { trinket: this.opts.trinket } : {}) } : {}), ...(this.opts.invite ? { invite: this.opts.invite, ...(this.opts.hostKey ? { host_key: this.opts.hostKey } : {}) } : {}) });
      this.openListeners.forEach((fn) => fn());
    };
    ws.onmessage = (ev) => {
      let msg: ServerMessage;
      try {
        msg = JSON.parse(String(ev.data)) as ServerMessage;
      } catch {
        return;
      }
      // 다른 탭이 같은 세션으로 접속해 밀려난 경우·초대 방 거절은 재접속하지 않는다
      if (msg.type === 'error' && isTerminalError(msg.code)) {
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
  setAppearance(character: CharacterKind, color: number, outfit?: Outfit): void {
    this.opts.character = character;
    this.opts.color = color;
    if (outfit) this.opts.outfit = outfit;
  }

  /** 재접속 때 다시 보낼 소품(없으면 빈손) */
  setTrinket(key: string | null, collectionKey: string | null): void {
    this.opts.trinket = key;
    this.opts.collectionKey = collectionKey;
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

  /** 이 소켓의 모든 처리기를 떼고 닫는다(장소를 바꿀 때 옛 연결의 종료·오류가 화면에 영향을 주지 않게) */
  detach(): void {
    this.handlers.clear();
    this.openListeners.clear();
    this.closeListeners.clear();
    this.close();
  }

  close(): void {
    this.closedByUser = true;
    this.ws?.close();
  }

  /** 초대 방 만료·방장 종료로 서버가 연결을 끊을 때 재접속하지 않게 미리 표시한다 */
  stopReconnect(): void { this.closedByUser = true; }
}

/** 다시 접속해도 소용없는 오류: 밀려남·정원 초과·초대 방 입장 거절(없음·만료·닫힘·내보내짐·가득 참) */
export function isTerminalError(code: string): boolean {
  return code === 'replaced' || code === 'room_full' || code.startsWith('invite_');
}

function defaultUrl(): string {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  return `${proto}://${location.host}/ws/room`;
}

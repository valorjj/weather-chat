/** docs/02-architecture.md §5.3. `type` 구별 유니온. */
import type { BoardSnapshot, CharacterKind, ChatEntry, Dir, Outfit, Player, RecentReport, WelcomePlace, You } from './types';

// ---- 클라이언트 → 서버
export type ClientMessage =
  | { type: 'join'; session_id: string; nickname: string; character: CharacterKind; color?: number; outfit?: Outfit; place_id?: string }
  | { type: 'move'; x: number; y: number; epoch?: number }
  | { type: 'chat'; text: string }
  | { type: 'appearance'; kind: CharacterKind; color: number; outfit?: Outfit }
  | { type: 'sit'; sitting: boolean }
  | { type: 'promote' };

// ---- 서버 → 클라이언트
export type ErrorCode =
  | 'join_required' | 'invalid_message' | 'invalid_session'
  | 'invalid_nickname' | 'invalid_place' | 'room_full' | 'replaced';

export type ServerMessage =
  | { type: 'welcome'; you: You; players: Player[]; board: BoardSnapshot; capacity: number; player_count: number; recent_chat?: ChatEntry[]; place?: WelcomePlace }
  | { type: 'player_joined'; player: Player }
  | { type: 'player_left'; session_id: string }
  | { type: 'player_moved'; session_id: string; x: number; y: number; dir: Dir }
  | { type: 'move_rejected'; x: number; y: number; dir: Dir; epoch?: number }
  | { type: 'chat'; session_id: string; nickname: string; text: string; ts?: string }
  | { type: 'chat_rejected'; reason: 'banned' | 'rate_limited' | 'spectator' | 'invalid' }
  | { type: 'player_updated'; player: Player }
  | { type: 'player_sat'; session_id: string; sitting: boolean; x: number; y: number; dir: Dir }
  | { type: 'sit_rejected'; reason: 'no_bench' | 'taken' }
  | { type: 'appearance_rejected'; reason: 'rate_limited' }
  | { type: 'capacity'; player_count: number; capacity: number; seat_available: boolean }
  | { type: 'promoted'; you: You; player: Player }
  | { type: 'promote_rejected'; reason: 'full' | 'not_spectator' }
  | { type: 'report_added'; report: RecentReport; board: BoardSnapshot }
  | { type: 'board_updated'; board: BoardSnapshot }
  | { type: 'error'; code: ErrorCode; message: string };

export type ServerMessageType = ServerMessage['type'];
export type ServerMessageOf<T extends ServerMessageType> = Extract<ServerMessage, { type: T }>;

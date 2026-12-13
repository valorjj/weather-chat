/** docs/02-architecture.md §5.3. `type` 구별 유니온. */
import type { BoardSnapshot, CharacterKind, ChatEntry, Dir, Outfit, Player, RecentReport, WelcomeInvite, WelcomePlace, You } from './types';

// ---- 클라이언트 → 서버
export type ClientMessage =
  | { type: 'join'; session_id: string; nickname: string; character: CharacterKind; color?: number; outfit?: Outfit; place_id?: string; invite?: string; host_key?: string; trinket?: string; collection_key?: string }
  | { type: 'move'; x: number; y: number; epoch?: number }
  | { type: 'chat'; text: string }
  | { type: 'appearance'; kind: CharacterKind; color: number; outfit?: Outfit }
  | { type: 'trinket'; trinket: string | null; collection_key?: string } // 들고 다니는 소품 고르기/비우기(ADR-167). 고를 때만 열쇠로 서버가 소유를 확인
  | { type: 'sit'; sitting: boolean }
  | { type: 'promote' }
  | { type: 'kick'; session_id: string } // 초대 방 방장 전용(ADR-152)
  | { type: 'close_room' };

// ---- 서버 → 클라이언트
export type ErrorCode =
  | 'join_required' | 'invalid_message' | 'invalid_session'
  | 'invalid_nickname' | 'invalid_place' | 'room_full' | 'replaced'
  // 초대 방(ADR-152): 입장 거절 사유와 방장 명령 오류
  | 'invite_not_found' | 'invite_expired' | 'invite_closed' | 'invite_kicked' | 'invite_full'
  | 'not_host' | 'invalid_target' | 'too_many_kicked'
  | 'trinket_not_owned';

export type ServerMessage =
  | { type: 'welcome'; you: You; players: Player[]; board: BoardSnapshot; capacity: number; player_count: number; recent_chat?: ChatEntry[]; place?: WelcomePlace; invite?: WelcomeInvite }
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
  | { type: 'trinket_rejected'; reason: 'rate_limited' }
  | { type: 'capacity'; player_count: number; capacity: number; seat_available: boolean }
  | { type: 'promoted'; you: You; player: Player }
  | { type: 'promote_rejected'; reason: 'full' | 'not_spectator' }
  | { type: 'report_added'; report: RecentReport; board: BoardSnapshot }
  | { type: 'board_updated'; board: BoardSnapshot }
  | { type: 'invite_expiring'; expires_at: string; seconds_left: number }
  | { type: 'invite_closed'; reason: 'expired' | 'closed_by_host' }
  | { type: 'error'; code: ErrorCode; message: string };

export type ServerMessageType = ServerMessage['type'];
export type ServerMessageOf<T extends ServerMessageType> = Extract<ServerMessage, { type: T }>;

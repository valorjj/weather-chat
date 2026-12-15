/** docs/02-architecture.md §5.3. `type` 구별 유니온. */
import type { BoardSnapshot, RewardInfo, WeatherReportHarnessOutput, CharacterKind, ChatEntry, Dir, NoteInfo, Outfit, Player, RecentReport, WelcomeInvite, WelcomePlace, You } from './types';

// ---- 클라이언트 → 서버
export type ClientMessage =
  | { type: 'join'; session_id: string; nickname: string; character: CharacterKind; color?: number; outfit?: Outfit; place_id?: string; invite?: string; host_key?: string; trinket?: string; collection_key?: string }
  | { type: 'move'; x: number; y: number; epoch?: number }
  | { type: 'chat'; text: string }
  | { type: 'appearance'; kind: CharacterKind; color: number; outfit?: Outfit }
  | { type: 'trinket'; trinket: string | null; collection_key?: string } // 들고 다니는 소품 고르기/비우기(ADR-167). 고를 때만 열쇠로 서버가 소유를 확인
  | { type: 'sit'; sitting: boolean }
  // 쪽지(ADR-168). 사람 식별은 collection_key(서버엔 해시로만), 칸은 서버가 아는 내 위치
  | { type: 'note_add'; text: string; collection_key: string }
  | { type: 'note_like'; id: number; collection_key: string } // 공감 켜기/끄기
  | { type: 'note_report'; id: number; collection_key: string }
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

export type NoteRejectReason =
  | 'unavailable' | 'spectator' | 'key_required' | 'rate_limited' | 'invalid' | 'banned'
  | 'bad_tile' | 'tile_taken' | 'daily_limit' | 'not_found' | 'own_note' | 'limit' | 'error';

export type ServerMessage =
  | { type: 'welcome'; you: You; players: Player[]; board: BoardSnapshot; capacity: number; player_count: number; recent_chat?: ChatEntry[]; notes?: NoteInfo[]; place?: WelcomePlace; invite?: WelcomeInvite }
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
  | { type: 'note_added'; note: NoteInfo }
  | { type: 'note_updated'; id: number; likes: number; liked?: boolean } // liked 는 요청한 사람에게만
  | { type: 'note_removed'; id: number; reason: 'pushed' | 'hidden' | 'expired' }
  | { type: 'note_rejected'; reason: NoteRejectReason; id?: number }
  | { type: 'note_reported'; id: number }
  | { type: 'note_news'; count: number } // 입장 직후: 내 쪽지에 지난번 이후 늘어난 공감 수
  | { type: 'capacity'; player_count: number; capacity: number; seat_available: boolean }
  | { type: 'promoted'; you: You; player: Player }
  | { type: 'promote_rejected'; reason: 'full' | 'not_spectator' }
  | { type: 'report_added'; report: RecentReport; board: BoardSnapshot }
  | { type: 'board_updated'; board: BoardSnapshot }
  // 내가 보낸 제보의 비동기 처리 결과(ADR-175). 제보자 본인에게만. error 가 있으면 정리 실패
  | { type: 'report_result'; job_id: string; result?: WeatherReportHarnessOutput; is_fallback?: boolean; reward?: RewardInfo | null; report_id?: number; error?: 'failed' }
  | { type: 'invite_expiring'; expires_at: string; seconds_left: number }
  | { type: 'invite_closed'; reason: 'expired' | 'closed_by_host' }
  | { type: 'error'; code: ErrorCode; message: string };

export type ServerMessageType = ServerMessage['type'];
export type ServerMessageOf<T extends ServerMessageType> = Extract<ServerMessage, { type: T }>;

/**
 * 쪽지(남의 흔적)의 화면 규칙 (ADR-165 A, ADR-168). DOM·Phaser 없음(vitest 로 시험).
 * 쓴 사람의 정보는 서버가 주지 않는다. 내 쪽지는 서버가 정한 `mine` 으로만 안다.
 */
import type { NoteInfo, NoteRejectReason } from '../protocol';

export const NOTE_MAX = 40;
export const NOTE_PER_DAY = 3;

/** 장소 안의 쪽지 목록. 칸(x,y)마다 한 장 */
export class NoteBoard {
  private byId = new Map<number, NoteInfo>();

  reset(list: readonly NoteInfo[] = []): void {
    this.byId.clear();
    list.forEach((n) => this.byId.set(n.id, n));
  }
  upsert(n: NoteInfo): void { this.byId.set(n.id, n); }
  remove(id: number): NoteInfo | undefined {
    const n = this.byId.get(id);
    this.byId.delete(id);
    return n;
  }
  /** 공감 수(와 내 공감 여부)를 바꾼다. 없는 쪽지면 undefined */
  setLikes(id: number, likes: number, liked?: boolean): NoteInfo | undefined {
    const n = this.byId.get(id);
    if (!n) return undefined;
    const next = { ...n, likes: Math.max(0, likes), ...(liked === undefined ? {} : { liked }) };
    this.byId.set(id, next);
    return next;
  }
  get(id: number): NoteInfo | undefined { return this.byId.get(id); }
  at(x: number, y: number): NoteInfo | undefined {
    for (const n of this.byId.values()) if (n.x === x && n.y === y) return n;
    return undefined;
  }
  all(): NoteInfo[] { return [...this.byId.values()]; }
  get size(): number { return this.byId.size; }
}

/** 칸 위의 하트 숫자: 공감이 없으면 안 그린다. 100 이상은 '99+' */
export function heartText(likes: number): string | null {
  if (!(likes > 0)) return null;
  return likes > 99 ? '99+' : String(Math.floor(likes));
}

/** 입력 정리(앞뒤·연속 공백, 서버와 같은 규칙)와 글자 수(코드 포인트 기준, 서버 len 과 같다) */
export function draftState(raw: string): { text: string; count: number; ok: boolean } {
  const text = raw.replace(/\s+/g, ' ').trim();
  const count = Array.from(text).length;
  return { text, count, ok: count >= 1 && count <= NOTE_MAX };
}

export interface WriteEnv {
  welcomed: boolean;
  role: 'player' | 'spectator' | null;
  invite: boolean;
  sitting: boolean;
  tile: { x: number; y: number } | null;
  blocked: (x: number, y: number) => boolean;
  canSit: (x: number, y: number) => boolean;
  noteAt: (x: number, y: number) => NoteInfo | undefined;
}

/** 지금 자리에 쪽지를 놓을 수 없으면 이유 문구, 놓을 수 있으면 null. (서버가 같은 규칙으로 다시 확인한다) */
export function writeBlock(e: WriteEnv): string | null {
  if (e.invite) return '초대 방에서는 쪽지를 쓸 수 없어요';
  if (!e.welcomed || !e.tile) return '입장하면 쪽지를 쓸 수 있어요';
  if (e.role !== 'player') return '관람 중에는 쪽지를 쓸 수 없어요';
  if (e.sitting || e.canSit(e.tile.x, e.tile.y)) return '앉는 자리에는 쪽지를 놓을 수 없어요';
  if (e.blocked(e.tile.x, e.tile.y)) return '여기에는 쪽지를 놓을 수 없어요';
  if (e.noteAt(e.tile.x, e.tile.y)) return '이미 쪽지가 있는 자리예요. 다른 자리로 옮겨 보세요';
  return null;
}

export const NOTE_REJECT_TEXT: Record<NoteRejectReason, string> = {
  unavailable: '이곳에서는 쪽지를 쓸 수 없어요',
  spectator: '관람 중에는 쪽지를 쓸 수 없어요',
  key_required: '쪽지를 쓰려면 브라우저 저장소가 필요해요',
  rate_limited: '조금 천천히 해 주세요',
  invalid: `쪽지는 1~${NOTE_MAX}자로 써 주세요`,
  banned: '쓸 수 없는 표현이 있어요. 연락처·욕설은 안 돼요',
  bad_tile: '여기에는 쪽지를 놓을 수 없어요',
  tile_taken: '방금 이 자리에 다른 쪽지가 놓였어요. 다른 자리로 옮겨 보세요',
  daily_limit: `오늘 쪽지는 ${NOTE_PER_DAY}장을 다 썼어요. 내일 또 남겨 주세요`,
  not_found: '이미 사라진 쪽지예요',
  own_note: '내 쪽지예요',
  limit: '오늘은 여기까지만 할 수 있어요',
  error: '지금은 처리하지 못했어요. 잠시 뒤 다시 해 주세요',
};

export const rejectText = (r: NoteRejectReason): string => NOTE_REJECT_TEXT[r] ?? NOTE_REJECT_TEXT.error;

export const newsText = (count: number): string => `내 쪽지에 ${count}명이 공감했어요`;

/** 서버 시각(초) 기준 '방금 / N분 전 / N시간 전' */
export function timeAgo(createdSec: number, nowMs: number): string {
  const s = Math.max(0, Math.floor(nowMs / 1000 - createdSec));
  if (s < 60) return '방금';
  if (s < 3600) return `${Math.floor(s / 60)}분 전`;
  return `${Math.floor(s / 3600)}시간 전`;
}

// ---- 펼친 쪽지 창 상태 ----
/** id: 펼쳐진 쪽지. pinned: 눌러서 연 것(내가 닫을 때까지 유지). dismissed: 그 칸에 선 채로 닫은 쪽지(다시 안 열림) */
export interface CardState { id: number | null; pinned: boolean; dismissed: number | null }
export const CARD_CLOSED: CardState = { id: null, pinned: false, dismissed: null };

/** 내 칸이 바뀌었거나 쪽지가 바뀌었을 때. noteId = 지금 내가 선 칸의 쪽지(없으면 null) */
export function cardOnTile(s: CardState, noteId: number | null): CardState {
  if (s.pinned) {
    // 눌러서 연 창은 걸어가도 유지. 다른 쪽지 위에 서면 그 쪽지로 바뀐다
    return noteId !== null && noteId !== s.id ? { id: noteId, pinned: false, dismissed: null } : s;
  }
  if (noteId === null) return CARD_CLOSED;
  if (noteId === s.dismissed) return { id: null, pinned: false, dismissed: noteId };
  return s.id === noteId ? s : { id: noteId, pinned: false, dismissed: null };
}

/** 쪽지를 눌렀을 때 */
export function cardPin(_s: CardState, id: number): CardState { return { id, pinned: true, dismissed: null }; }

/** Esc·바깥 클릭·닫기. standingId = 내가 서 있는 칸의 쪽지(그 위에서 닫았으면 다시 열지 않는다) */
export function cardDismiss(s: CardState, standingId: number | null): CardState {
  if (s.id === null) return s;
  return { id: null, pinned: false, dismissed: standingId === s.id ? s.id : null };
}

export function cardOnRemoved(s: CardState, id: number): CardState {
  return s.id === id ? CARD_CLOSED : s.dismissed === id ? { ...s, dismissed: null } : s;
}

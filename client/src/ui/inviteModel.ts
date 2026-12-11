/** 초대 방(T75, ADR-151·152·160)의 문구·상태 규칙. DOM 없이 시험할 수 있게 순수 함수로만 둔다 */

export const INVITE_PARAM = 'invite';
export const INVITE_HOURS = [1, 3, 12] as const;
export type InviteHours = (typeof INVITE_HOURS)[number];
export const INVITE_CAPACITY = 15;
export const hoursLabel = (h: number): string => `${h}시간`;

/** 서버 토큰은 token_urlsafe(16) = 22자. 모양이 이상하면 서버에 묻지 않고 '없는 링크'로 안내한다 */
const TOKEN_RE = /^[A-Za-z0-9_-]{16,64}$/;

/** 정직한 안내 문구(ADR-160). '회사 비밀 공유' 같은 표현은 쓰지 않는다 */
export const INVITE_NOTES: string[] = [
  '익명 수다방이에요. 링크를 받은 사람만 들어와요.',
  '대화는 서버에 남지 않아요. 화면 캡처는 막을 수 없어요.',
  '날씨 제보는 그 지역 집계에 들어가요.',
  '서버 점검·재시작 때 방이 닫힐 수 있어요.',
];
export const INVITE_HEADING = '익명 수다방';

export interface InviteUrl {
  /** 주소에 invite 값이 있었는가(비어 있거나 이상해도 true — 주소창에서는 항상 지운다) */
  present: boolean;
  /** 모양이 맞는 토큰, 아니면 null */
  token: string | null;
  /** invite 만 뺀 주소(경로+나머지 쿼리+해시). replaceState 에 그대로 쓴다 */
  clean: string;
}

export function parseInviteUrl(href: string): InviteUrl {
  let u: URL;
  try { u = new URL(href); } catch { return { present: false, token: null, clean: '/' }; }
  const raw = u.searchParams.get(INVITE_PARAM);
  const present = u.searchParams.has(INVITE_PARAM);
  u.searchParams.delete(INVITE_PARAM);
  return { present, token: raw !== null && TOKEN_RE.test(raw) ? raw : null, clean: `${u.pathname}${u.search}${u.hash}` };
}

export const inviteLink = (origin: string, token: string): string => `${origin}/?${INVITE_PARAM}=${token}`;

// ---- 방장 키: 방을 만든 브라우저에만 둔다(링크에는 절대 넣지 않는다)
type Store = Pick<Storage, 'getItem' | 'setItem'>;
const HOST_KEYS = 'wc:inviteHosts';
const HOST_KEYS_MAX = 10;
interface HostEntry { k: string; e: number }

function readHosts(store: Store | undefined): Record<string, HostEntry> {
  try {
    const v: unknown = JSON.parse(store?.getItem(HOST_KEYS) ?? '{}');
    return v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, HostEntry>) : {};
  } catch { return {}; }
}

/** 만료된 항목은 저장할 때 함께 지운다. 토큰별 한 줄, 최대 10개 */
export function saveHostKey(token: string, hostKey: string, expiresAtMs: number, store: Store | undefined, nowMs = Date.now()): void {
  const live = Object.entries(readHosts(store)).filter(([t, h]) => t !== token && typeof h?.k === 'string' && h.e > nowMs);
  live.push([token, { k: hostKey, e: expiresAtMs }]);
  try { store?.setItem(HOST_KEYS, JSON.stringify(Object.fromEntries(live.slice(-HOST_KEYS_MAX)))); } catch { /* 저장 불가면 방장 권한 없이 입장 */ }
}

export function loadHostKey(token: string, store: Store | undefined, nowMs = Date.now()): string | null {
  const h = readHosts(store)[token];
  return h && typeof h.k === 'string' && h.e > nowMs ? h.k : null;
}

// ---- 남은 시간
/** 만료까지 남은 초(올림, 0 이상). 시각을 읽을 수 없으면 0 */
export function secondsLeft(expiresAt: string, nowMs: number): number {
  const t = Date.parse(expiresAt);
  return Number.isNaN(t) ? 0 : Math.max(0, Math.ceil((t - nowMs) / 1000));
}

/** 12시간 방의 첫 값 '12:00:00' 이 가장 넓다(8글자). 1시간 미만은 '59:59' */
export function formatRemaining(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = String(s % 60).padStart(2, '0');
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
}

export const WIDEST_REMAINING = formatRemaining(12 * 3600);

export function expiringNotice(secondsLeftNow: number): string {
  const min = Math.max(1, Math.ceil(secondsLeftNow / 60));
  return `${min}분 뒤에 이 방이 닫혀요. 할 말은 지금 해 두세요.`;
}

export function formatWait(sec: number): string {
  const s = Math.max(1, Math.ceil(sec));
  if (s < 60) return `${s}초`;
  const m = Math.ceil(s / 60);
  if (m < 60) return `${m}분`;
  const h = Math.floor(m / 60);
  const r = m % 60;
  return r === 0 ? `${h}시간` : `${h}시간 ${r}분`;
}

// ---- 문구
const REJECT_TEXT: Record<string, string> = {
  invite_not_found: '없는 초대 링크예요. 링크가 끝까지 복사됐는지 확인해 주세요.',
  invite_expired: '이 초대 방은 시간이 다 돼서 닫혔어요.',
  invite_closed: '방장이 이 방을 닫았어요.',
  invite_kicked: '이 방에서 내보내져서 다시 들어갈 수 없어요.',
  invite_full: `방이 가득 찼어요(최대 ${INVITE_CAPACITY}명). 조금 뒤에 다시 눌러 보세요.`,
};

/** 입장 거절 코드 → 안내 문구. 초대 방 코드가 아니면 null */
export function rejectText(code: string): string | null {
  return REJECT_TEXT[code] ?? null;
}

export const NOT_FOUND_TEXT = REJECT_TEXT.invite_not_found;

export function closedText(reason: string): string {
  return reason === 'closed_by_host' ? '방장이 방을 닫았어요.' : '시간이 다 돼서 방이 닫혔어요.';
}

export const KICKED_IN_ROOM_TEXT = REJECT_TEXT.invite_kicked;

/** 방 만들기 실패 문구. 429 는 남은 시간(초)을 알려 준다 */
export function createErrorText(status: number, retryAfterSec: number | null): string {
  if (status === 429) return retryAfterSec ? `너무 자주 만들었어요. ${formatWait(retryAfterSec)} 뒤에 다시 만들 수 있어요.` : '너무 자주 만들었어요. 잠시 뒤에 다시 해 주세요.';
  if (status === 503) return '지금 열린 방이 너무 많아요. 조금 뒤에 다시 해 주세요.';
  if (status === 422) return '지역이나 시간을 다시 골라 주세요.';
  return '방을 만들지 못했어요. 잠시 뒤에 다시 해 주세요.';
}

export function hostCommandErrorText(code: string): string | null {
  if (code === 'not_host') return '방장만 할 수 있어요.';
  if (code === 'invalid_target') return '이미 나간 사람이에요.';
  if (code === 'too_many_kicked') return '더 이상 내보낼 수 없어요.';
  return null;
}

// ---- 방 안 상태
export interface InviteRoomState { expiresAtMs: number; isHost: boolean }

/** welcome.invite → 방 상태. 초대 방이 아니면 null (is_host 는 정확히 true 일 때만 방장) */
export function roomStateOf(invite: { expires_at: string; is_host: boolean } | undefined | null): InviteRoomState | null {
  if (!invite) return null;
  const t = Date.parse(invite.expires_at);
  return { expiresAtMs: Number.isNaN(t) ? 0 : t, isHost: invite.is_host === true };
}

/** 다른 캐릭터를 눌렀을 때 '내보내기'를 물을 수 있는가: 방장이고 나 자신이 아닐 때만 */
export function canKick(room: InviteRoomState | null, targetId: string, myId: string): boolean {
  return room !== null && room.isHost && targetId !== myId;
}

/** 사무실 이름 표시(welcome.place.label 이 비면 대체) */
export function roomTitle(label: string | undefined): string {
  return label && label.trim() ? label.trim() : '초대 방';
}

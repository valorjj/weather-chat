/** 채팅 기록 창의 순수 로직 (ADR-051). DOM과 분리해 테스트한다. */
import type { ChatEntry } from '../protocol';

export const LOG_MAX_LINES = 100;
export const NEAR_BOTTOM_PX = 24;
export const COLLAPSED_LINES = 3;

export interface LogLine {
  kind: 'chat' | 'notice';
  /** epoch ms */
  ts: number;
  /** 보낸 사람(chat만) */
  sessionId?: string;
  nickname?: string;
  text: string;
}

function parseTs(iso: string | undefined, fallback: number): number {
  const t = iso ? Date.parse(iso) : NaN;
  return Number.isNaN(t) ? fallback : t;
}

export function chatLine(m: { session_id: string; nickname: string; text: string; ts?: string }, nowMs: number): LogLine {
  return { kind: 'chat', ts: parseTs(m.ts, nowMs), sessionId: m.session_id, nickname: m.nickname, text: m.text };
}

export function noticeLine(text: string, nowMs: number): LogLine {
  return { kind: 'notice', ts: nowMs, text };
}

export const joinNotice = (nickname: string, nowMs: number): LogLine => noticeLine(`${nickname}님이 입장했어요`, nowMs);

export function reportNotice(nickname: string, moodLabel: string, summary: string, nowMs: number): LogLine {
  const tail = [moodLabel, summary].filter(Boolean).join(' · ');
  return noticeLine(`${nickname}님이 날씨를 제보했어요${tail ? ` · ${tail}` : ''}`, nowMs);
}

/** 시각 → 오름차순(같은 시각이면 들어온 순서 유지), 최근 max개만 */
export function capLines(lines: readonly LogLine[], max = LOG_MAX_LINES): LogLine[] {
  const sorted = lines
    .map((l, i) => ({ l, i }))
    .sort((a, b) => a.l.ts - b.l.ts || a.i - b.i)
    .map((x) => x.l);
  return sorted.length > max ? sorted.slice(sorted.length - max) : sorted;
}

/** 입장 스냅샷(recent_chat) → 기록 줄. 순서가 어긋나 있어도 시각순으로 정렬한다. */
export function historyToLines(entries: readonly ChatEntry[] | undefined, nowMs: number): LogLine[] {
  return capLines((entries ?? []).map((e) => chatLine(e, nowMs)));
}

/** 새 줄을 맨 뒤에 붙이고 100줄을 넘으면 앞에서부터 버린다. dropped = 버려진 줄 수 */
export function appendLine(lines: readonly LogLine[], line: LogLine, max = LOG_MAX_LINES): { lines: LogLine[]; dropped: number } {
  const next = [...lines, line];
  const dropped = Math.max(0, next.length - max);
  return { lines: dropped ? next.slice(dropped) : next, dropped };
}

/** 사용자가 맨 아래 근처를 보고 있는가(이면 새 메시지가 와도 따라 내려간다) */
export function isNearBottom(m: { scrollTop: number; clientHeight: number; scrollHeight: number }, threshold = NEAR_BOTTOM_PX): boolean {
  return m.scrollHeight - m.scrollTop - m.clientHeight <= threshold;
}

export type ScrollAction = 'stick' | 'hold-and-flag';

/** 새 줄이 왔을 때: 맨 아래를 보고 있었거나 내가 보낸 글이면 따라 내려가고, 아니면 위치를 유지하고 '새 메시지'를 띄운다 */
export function onNewLine(wasNearBottom: boolean, mine: boolean): ScrollAction {
  return wasNearBottom || mine ? 'stick' : 'hold-and-flag';
}

/** 접힌(휴대폰) 상태의 읽지 않은 수. 내가 보낸 글은 세지 않는다. */
export function nextUnread(current: number, expanded: boolean, mine: boolean): number {
  return expanded || mine ? 0 : current + 1;
}

export function formatBadge(n: number): string {
  return n > 99 ? '99+' : String(n);
}

export function formatHHMM(ms: number): string {
  const d = new Date(ms);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

// ---- PC 채팅 기록 창 크기 조절 (ADR-107) ----
export interface LogSize { w: number; h: number }
export const LOG_DEFAULT_SIZE: LogSize = { w: 340, h: 136 };
export const LOG_MIN_SIZE: LogSize = { w: 220, h: 96 };
/** 맵(#stage) 대비 최대 비율: 폭 70%, 높이 80% */
export const LOG_MAX_RATIO = { w: 0.7, h: 0.8 };
export const LOG_KEY_STEP = 8;
export const LOG_SIZE_KEY = 'weather_chat_chatlog_size';
/** 목록 아래 안내줄(#chatlog-foot) 높이. h는 목록 높이라 최대치에서 뺀다 */
export const LOG_FOOT_PX = 18;

export function logMaxSize(stageW: number, stageH: number): LogSize {
  return {
    w: Math.max(LOG_MIN_SIZE.w, Math.floor(stageW * LOG_MAX_RATIO.w)),
    h: Math.max(LOG_MIN_SIZE.h, Math.floor(stageH * LOG_MAX_RATIO.h) - LOG_FOOT_PX),
  };
}

/** 최소~최대 범위 안으로 맞춘다(최대가 최소보다 작아도 최소가 이긴다). 정수로 반올림 */
export function clampLogSize(s: LogSize, max: LogSize): LogSize {
  const c = (v: number, lo: number, hi: number): number => Math.round(Math.min(Math.max(v, lo), Math.max(lo, hi)));
  return { w: c(s.w, LOG_MIN_SIZE.w, max.w), h: c(s.h, LOG_MIN_SIZE.h, max.h) };
}

/** 저장된 문자열 → 크기. 이상하면 null(호출쪽이 기본값 사용) */
export function parseStoredSize(raw: string | null | undefined): LogSize | null {
  if (!raw) return null;
  try {
    const v: unknown = JSON.parse(raw);
    if (!v || typeof v !== 'object') return null;
    const { w, h } = v as Record<string, unknown>;
    if (typeof w !== 'number' || typeof h !== 'number' || !Number.isFinite(w) || !Number.isFinite(h)) return null;
    if (w < LOG_MIN_SIZE.w || h < LOG_MIN_SIZE.h || w > 4000 || h > 4000) return null;
    return { w: Math.round(w), h: Math.round(h) };
  } catch { return null; }
}

/** 오른쪽 위 모서리를 (dx, dy)만큼 끌 때: 폭은 오른쪽으로, 높이는 위로 늘어난다 */
export function dragLogSize(start: LogSize, dx: number, dy: number, max: LogSize): LogSize {
  return clampLogSize({ w: start.w + dx, h: start.h - dy }, max);
}

/** 손잡이에서 방향키: 오른쪽·위는 키우고 왼쪽·아래는 줄인다. 다른 키는 null */
export function keyLogSize(start: LogSize, key: string, max: LogSize, step = LOG_KEY_STEP): LogSize | null {
  const d: Record<string, [number, number]> = {
    ArrowRight: [step, 0], ArrowLeft: [-step, 0], ArrowUp: [0, step], ArrowDown: [0, -step],
  };
  const v = d[key];
  return v ? clampLogSize({ w: start.w + v[0], h: start.h + v[1] }, max) : null;
}

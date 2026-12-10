/** 내 제보 단어가 현황판 '많이 나온 말'에 오른 것을 세는 순수 로직 (ADR-131 4단계). 기록은 이 브라우저(localStorage)에만 남는다 */

export const USED_WINDOW_MS = 60 * 60 * 1000; // 서버 집계 창(60분)
export const USED_KEEP_MS = 7 * 24 * 60 * 60 * 1000;
export const USED_MAX_REPORTS = 30;
export const USED_MAX_HITS = 100;
export const RECAP_MIN_AGE_MS = 10 * 60 * 1000; // 방금 토스트로 본 것은 재입장 요약에서 잠시 뺀다(새로고침 직후 중복 방지)
const KEY = 'wc.used.v1';
const HIT_TEXT_WORDS = 2;

export interface MyReport { at: number; region: string; label: string; words: string[] }
export interface UsedHit { at: number; region: string; label: string; word: string; seen: boolean; recapped: boolean }
export interface UsedState { reports: MyReport[]; hits: UsedHit[] }
export const EMPTY_USED: UsedState = { reports: [], hits: [] };

/** 현황판 단어와 비교하는 정규화(서버는 단어를 그대로 세므로 유니코드 조합·공백·영문 대소문자만 맞춘다) */
export const normWord = (s: string): string => s.normalize('NFC').trim().toLowerCase();

/** 7일 지난 기록과 상한 넘는 오래된 기록을 버린다 */
export function pruneUsed(s: UsedState, now: number): UsedState {
  const fresh = (at: number): boolean => now - at <= USED_KEEP_MS;
  return {
    reports: s.reports.filter((r) => fresh(r.at)).slice(-USED_MAX_REPORTS),
    hits: s.hits.filter((h) => fresh(h.at)).slice(-USED_MAX_HITS),
  };
}

export function addMyReport(s: UsedState, r: MyReport, now: number): UsedState {
  const words = [...new Set(r.words.map(normWord).filter(Boolean))];
  if (!words.length || !r.region) return s;
  return pruneUsed({ ...s, reports: [...s.reports, { ...r, words }] }, now);
}

/**
 * 지금 현황판 단어(topWords)에 내 제보 단어가 있으면 센다.
 * - 같은 지역의 60분 안 제보만 본다(그 뒤엔 내 말이 집계에 없다).
 * - 같은 지역·같은 단어는 최근 60분에 이미 센 적 있으면 다시 안 센다(제보를 여러 번 해도 한 번).
 * seen: 토스트로 바로 보여 줄 것인가(true) / 입장 때 발견해 요약에 쓸 것인가(false)
 */
export function detectHits(s: UsedState, region: string, topWords: readonly string[], now: number, seen: boolean): { state: UsedState; fresh: UsedHit[] } {
  const top = new Set(topWords.map(normWord));
  const fresh: UsedHit[] = [];
  const counted = (w: string): boolean => [...s.hits, ...fresh].some((h) => h.region === region && h.word === w && now - h.at < USED_WINDOW_MS);
  for (const r of s.reports) {
    const age = now - r.at;
    if (r.region !== region || age < 0 || age >= USED_WINDOW_MS) continue;
    for (const w of r.words) {
      if (top.has(w) && !counted(w)) fresh.push({ at: now, region, label: r.label, word: w, seen, recapped: false });
    }
  }
  return { state: fresh.length ? pruneUsed({ ...s, hits: [...s.hits, ...fresh] }, now) : s, fresh };
}

/** 재입장 요약: 아직 요약하지 않은 횟수. 토스트로 본 지 얼마 안 된 것(RECAP_MIN_AGE_MS 미만)은 다음으로 미룬다 */
export function takeRecap(s: UsedState, now: number): { state: UsedState; count: number } {
  let count = 0;
  const hits = s.hits.map((h) => {
    if (h.recapped || (h.seen && now - h.at < RECAP_MIN_AGE_MS)) return h;
    count++;
    return { ...h, recapped: true };
  });
  return { state: count ? { ...s, hits } : s, count };
}

/** 현황판에서 별(★)로 표시할 내 단어: 이 지역의 60분 안 제보 단어(정규화된 값) */
export function myActiveWords(s: UsedState, region: string, now: number): Set<string> {
  const out = new Set<string>();
  for (const r of s.reports) if (r.region === region && now - r.at >= 0 && now - r.at < USED_WINDOW_MS) r.words.forEach((w) => out.add(w));
  return out;
}

/** 받침 있으면 '이', 없으면 '가'. 한글이 아니면 null */
function josaI(word: string): '이' | '가' | null {
  const c = word.charCodeAt(word.length - 1);
  if (c < 0xac00 || c > 0xd7a3) return null;
  return (c - 0xac00) % 28 ? '이' : '가';
}

/** '덕분에' 같은 인과 표현 없이, 내 말이 함께 올랐다는 사실만 말한다. 한 번에 여러 단어가 오르면 한 문장으로 묶는다(작은 화면에서 길어지지 않게 앞의 둘까지) */
export function hitText(allWords: readonly string[], label: string): string {
  const words = allWords.slice(0, HIT_TEXT_WORDS);
  const last = words[words.length - 1] ?? '';
  const list = words.map((w) => `'${w}'`).join('·');
  const j = josaI(last);
  return j
    ? `내가 말한 ${list}${j} ${label} 현황판에 올랐어요`
    : `내가 말한 ${list} 단어가 ${label} 현황판에 올랐어요`;
}

export const recapText = (count: number): string => `지난번 제보가 현황판에 ${count}번 올랐어요`;

// ---- localStorage (모든 접근 try/catch) ----

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const isStr = (v: unknown): v is string => typeof v === 'string';

export function loadUsed(now = Date.now()): UsedState {
  try {
    const raw: unknown = JSON.parse(localStorage.getItem(KEY) ?? 'null');
    if (!raw || typeof raw !== 'object') return EMPTY_USED;
    const { reports, hits } = raw as { reports?: unknown; hits?: unknown };
    const rs = (Array.isArray(reports) ? reports : []).filter((r): r is MyReport =>
      !!r && isNum(r.at) && isStr(r.region) && isStr(r.label) && Array.isArray(r.words) && r.words.every(isStr));
    const hs = (Array.isArray(hits) ? hits : []).filter((h): h is UsedHit =>
      !!h && isNum(h.at) && isStr(h.region) && isStr(h.label) && isStr(h.word) && typeof h.seen === 'boolean' && typeof h.recapped === 'boolean');
    return pruneUsed({ reports: rs, hits: hs }, now);
  } catch { return EMPTY_USED; }
}

export function saveUsed(s: UsedState): void {
  try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* 저장 불가(사생활 보호 모드 등)면 이번 접속에서만 동작 */ }
}

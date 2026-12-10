import { describe, expect, it } from 'vitest';
import {
  addMyReport, detectHits, EMPTY_USED, hitText, loadUsed, myActiveWords, normWord, pruneUsed, recapText, saveUsed,
  takeRecap, USED_KEEP_MS, USED_MAX_REPORTS, USED_WINDOW_MS, RECAP_MIN_AGE_MS,
} from './usedModel';

const T0 = 1_000_000_000_000;
const min = (n: number): number => n * 60_000;
const mine = (words: string[], at = T0, region = 'GN', label = '강남구') => addMyReport(EMPTY_USED, { at, region, label, words }, at);

describe('detectHits', () => {
  it('내 단어가 현황판에 있으면 한 번 센다', () => {
    const { fresh } = detectHits(mine(['칼바람', '추위']), 'GN', ['추위', '비'], T0 + min(1), true);
    expect(fresh.map((h) => h.word)).toEqual(['추위']);
  });
  it('같은 단어·지역은 60분 안에 한 번만(여러 번 호출·제보 두 건이어도)', () => {
    let s = addMyReport(mine(['추위']), { at: T0 + min(5), region: 'GN', label: '강남구', words: ['추위'] }, T0 + min(5));
    const a = detectHits(s, 'GN', ['추위'], T0 + min(6), true);
    expect(a.fresh).toHaveLength(1);
    s = a.state;
    expect(detectHits(s, 'GN', ['추위'], T0 + min(7), true).fresh).toHaveLength(0);
    expect(detectHits(s, 'GN', ['추위'], T0 + min(30), true).fresh).toHaveLength(0);
  });
  it('제보 집계 창(60분)이 지나면 세지 않는다', () => {
    expect(detectHits(mine(['추위']), 'GN', ['추위'], T0 + USED_WINDOW_MS, true).fresh).toHaveLength(0);
    expect(detectHits(mine(['추위']), 'GN', ['추위'], T0 + USED_WINDOW_MS - 1, true).fresh).toHaveLength(1);
  });
  it('지역이 다르면 세지 않는다', () => {
    expect(detectHits(mine(['추위']), 'SC', ['추위'], T0 + min(1), true).fresh).toHaveLength(0);
  });
  it('정규화: 공백·대소문자·유니코드 조합이 달라도 같은 단어', () => {
    const s = mine([' ABC ', '가'.normalize('NFD')]);
    const { fresh } = detectHits(s, 'GN', ['abc', '가'], T0 + 1, true);
    expect(fresh.map((h) => h.word).sort()).toEqual(['abc', '가']);
    expect(normWord(' Ａ ')).toBe(normWord('Ａ'));
  });
  it('60분이 지난 뒤 새 제보의 같은 단어는 다시 센다', () => {
    const s0 = detectHits(mine(['추위']), 'GN', ['추위'], T0 + min(1), true).state;
    const s1 = addMyReport(s0, { at: T0 + min(70), region: 'GN', label: '강남구', words: ['추위'] }, T0 + min(70));
    expect(detectHits(s1, 'GN', ['추위'], T0 + min(71), true).fresh).toHaveLength(1);
  });
  it('내 제보가 없거나 현황판이 비면 아무것도 안 센다', () => {
    expect(detectHits(EMPTY_USED, 'GN', ['추위'], T0, true).fresh).toHaveLength(0);
    expect(detectHits(mine(['추위']), 'GN', [], T0, true).fresh).toHaveLength(0);
  });
});

describe('addMyReport·pruneUsed', () => {
  it('중복 단어·빈 단어는 정리하고, 단어가 없으면 저장 안 함', () => {
    expect(mine(['a', 'A', ' ', 'b']).reports[0].words).toEqual(['a', 'b']);
    expect(mine([]).reports).toHaveLength(0);
  });
  it('7일이 지난 기록과 상한 초과분을 버린다', () => {
    const old = mine(['a'], T0);
    expect(pruneUsed(old, T0 + USED_KEEP_MS + 1).reports).toHaveLength(0);
    expect(pruneUsed(old, T0 + USED_KEEP_MS).reports).toHaveLength(1);
    let s = EMPTY_USED;
    for (let i = 0; i < USED_MAX_REPORTS + 5; i++) s = addMyReport(s, { at: T0 + i, region: 'GN', label: '강남구', words: ['w' + i] }, T0 + i);
    expect(s.reports).toHaveLength(USED_MAX_REPORTS);
    expect(s.reports[s.reports.length - 1].words[0]).toBe('w' + (USED_MAX_REPORTS + 4));
  });
});

describe('takeRecap', () => {
  it('입장 때 발견한 것(seen=false)은 바로 요약, 방금 본 것은 미룬다', () => {
    const s = detectHits(mine(['a', 'b']), 'GN', ['a', 'b'], T0 + 1, false).state;
    const r = takeRecap(s, T0 + 2);
    expect(r.count).toBe(2);
    expect(takeRecap(r.state, T0 + 3).count).toBe(0); // 한 번만
    const live = detectHits(mine(['a']), 'GN', ['a'], T0 + 1, true).state;
    expect(takeRecap(live, T0 + 2).count).toBe(0);
    expect(takeRecap(live, T0 + 1 + RECAP_MIN_AGE_MS).count).toBe(1);
  });
  it('0번이면 상태를 그대로 둔다', () => expect(takeRecap(EMPTY_USED, T0)).toEqual({ state: EMPTY_USED, count: 0 }));
});

describe('myActiveWords', () => {
  it('이 지역·60분 안 제보의 단어만', () => {
    const s = mine(['추위']);
    expect([...myActiveWords(s, 'GN', T0 + 1)]).toEqual(['추위']);
    expect(myActiveWords(s, 'SC', T0 + 1).size).toBe(0);
    expect(myActiveWords(s, 'GN', T0 + USED_WINDOW_MS).size).toBe(0);
  });
});

describe('문구', () => {
  it('받침에 맞는 조사, 한글이 아니면 단어로 받는다, 인과 표현 없음', () => {
    expect(hitText(['칼바람'], '강남구')).toBe("내가 말한 '칼바람'이 강남구 현황판에 올랐어요");
    expect(hitText(['추워'], '중구')).toBe("내가 말한 '추워'가 중구 현황판에 올랐어요");
    expect(hitText(['ok'], '중구')).toContain("'ok' 단어가");
    expect(hitText(['칼바람'], '강남구')).not.toContain('덕분');
    expect(hitText(['칼바람', '바람'], '강남구')).toBe("내가 말한 '칼바람'·'바람'이 강남구 현황판에 올랐어요");
    expect(hitText(['가', '나', '다', '라'], '중구')).toBe("내가 말한 '가'·'나'가 중구 현황판에 올랐어요");
    expect(recapText(3)).toBe('지난번 제보가 현황판에 3번 올랐어요');
  });
});

describe('localStorage', () => {
  it('저장·불러오기, 깨진 값·접근 오류는 빈 상태', () => {
    const store = new Map<string, string>();
    const ls = { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => { store.set(k, v); } };
    // @ts-expect-error 테스트용 대체
    globalThis.localStorage = ls;
    const s = mine(['추위'], Date.now());
    saveUsed(s);
    expect(loadUsed()).toEqual(s);
    store.set('wc.used.v1', '{broken');
    expect(loadUsed()).toEqual(EMPTY_USED);
    store.set('wc.used.v1', JSON.stringify({ reports: [{ at: 'x' }, null], hits: 5 }));
    expect(loadUsed()).toEqual(EMPTY_USED);
    // @ts-expect-error 접근 자체가 던지는 환경
    globalThis.localStorage = { getItem() { throw new Error('denied'); }, setItem() { throw new Error('denied'); } };
    expect(loadUsed()).toEqual(EMPTY_USED);
    expect(() => saveUsed(s)).not.toThrow();
  });
});

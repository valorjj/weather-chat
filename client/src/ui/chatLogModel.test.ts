import { describe, expect, it } from 'vitest';
import {
  appendLine, capLines, chatLine, formatBadge, formatHHMM, historyToLines, isNearBottom, joinNotice,
  LOG_MAX_LINES, nextUnread, noticeLine, onNewLine, reportNotice,
} from './chatLogModel';

const entry = (ts: string, text: string, sid = 's1') => ({ ts, session_id: sid, nickname: 'a#1234', text });

describe('history', () => {
  it('sorts snapshot entries by time and keeps arrival order for ties', () => {
    const lines = historyToLines([
      entry('2026-12-09T10:02:00Z', 'c'), entry('2026-12-09T10:00:00Z', 'a'), entry('2026-12-09T10:02:00Z', 'd'),
    ], 0);
    expect(lines.map((l) => l.text)).toEqual(['a', 'c', 'd']);
  });
  it('handles missing recent_chat (older server) and bad timestamps', () => {
    expect(historyToLines(undefined, 5)).toEqual([]);
    expect(chatLine({ session_id: 's', nickname: 'n', text: 't', ts: 'oops' }, 123).ts).toBe(123);
    expect(chatLine({ session_id: 's', nickname: 'n', text: 't' }, 77).ts).toBe(77);
  });
  it('caps to the newest 100 lines', () => {
    const many = Array.from({ length: 130 }, (_, i) => noticeLine(`n${i}`, i));
    const out = capLines(many);
    expect(out).toHaveLength(LOG_MAX_LINES);
    expect(out[0].text).toBe('n30');
    expect(out.at(-1)?.text).toBe('n129');
  });
});

describe('appendLine', () => {
  it('appends and drops the oldest beyond 100', () => {
    let lines = Array.from({ length: 100 }, (_, i) => noticeLine(`n${i}`, i));
    const r = appendLine(lines, noticeLine('new', 200));
    lines = r.lines;
    expect(r.dropped).toBe(1);
    expect(lines).toHaveLength(100);
    expect(lines[0].text).toBe('n1');
    expect(lines.at(-1)?.text).toBe('new');
  });
  it('does not drop under the limit', () => {
    expect(appendLine([], noticeLine('x', 1)).dropped).toBe(0);
  });
});

describe('scroll behaviour', () => {
  it('detects near-bottom with a threshold', () => {
    expect(isNearBottom({ scrollTop: 100, clientHeight: 100, scrollHeight: 200 })).toBe(true);
    expect(isNearBottom({ scrollTop: 80, clientHeight: 100, scrollHeight: 200 })).toBe(true); // 20px 위
    expect(isNearBottom({ scrollTop: 0, clientHeight: 100, scrollHeight: 400 })).toBe(false);
  });
  it('sticks when at bottom or mine, otherwise holds and flags', () => {
    expect(onNewLine(true, false)).toBe('stick');
    expect(onNewLine(false, true)).toBe('stick');
    expect(onNewLine(false, false)).toBe('hold-and-flag');
  });
});

describe('unread badge', () => {
  it('counts only others\' lines while collapsed', () => {
    expect(nextUnread(0, false, false)).toBe(1);
    expect(nextUnread(2, false, false)).toBe(3);
    expect(nextUnread(2, false, true)).toBe(0);
    expect(nextUnread(2, true, false)).toBe(0);
  });
  it('formats large counts', () => {
    expect(formatBadge(3)).toBe('3');
    expect(formatBadge(120)).toBe('99+');
  });
});

describe('notices and time', () => {
  it('builds notices', () => {
    expect(joinNotice('민수#ab12', 1).text).toBe('민수#ab12님이 입장했어요');
    expect(reportNotice('민수#ab12', '쌀쌀한 바람', '바람이 차요', 1).text).toBe('민수#ab12님이 날씨를 제보했어요 · 쌀쌀한 바람 · 바람이 차요');
    expect(reportNotice('a', '', '', 1).text).toBe('a님이 날씨를 제보했어요');
    expect(joinNotice('x', 1).kind).toBe('notice');
  });
  it('formats HH:MM with zero padding', () => {
    const d = new Date(2026, 11, 9, 7, 5).getTime();
    expect(formatHHMM(d)).toBe('07:05');
  });
});

import {
  LOG_DEFAULT_SIZE, LOG_MIN_SIZE, clampLogSize, dragLogSize, keyLogSize, logMaxSize, parseStoredSize,
} from './chatLogModel';

describe('채팅 기록 창 크기 (ADR-107)', () => {
  const max = logMaxSize(960, 640);
  it('최대는 맵 폭 70%·높이 80%(안내줄 제외)', () => {
    expect(max).toEqual({ w: 672, h: 494 });
  });
  it('범위 맞춤: 최소·최대로 자르고 작은 맵에서도 최소 유지', () => {
    expect(clampLogSize({ w: 10, h: 10 }, max)).toEqual(LOG_MIN_SIZE);
    expect(clampLogSize({ w: 9999, h: 9999 }, max)).toEqual(max);
    expect(clampLogSize({ w: 300.4, h: 120.6 }, max)).toEqual({ w: 300, h: 121 });
    expect(clampLogSize({ w: 340, h: 136 }, { w: 100, h: 50 })).toEqual(LOG_MIN_SIZE);
  });
  it('저장 값 검증: 정상만 통과', () => {
    expect(parseStoredSize('{"w":300,"h":150}')).toEqual({ w: 300, h: 150 });
    for (const bad of [null, undefined, '', 'abc', '[]', '{"w":"1","h":2}', '{"w":100,"h":150}', '{"w":300,"h":5}',
      '{"w":1e9,"h":150}', '{"w":300}', 'null', '5']) {
      expect(parseStoredSize(bad as string | null)).toBeNull();
    }
  });
  it('끌기: 오른쪽·위로 끌면 커지고 범위를 넘지 않는다', () => {
    expect(dragLogSize(LOG_DEFAULT_SIZE, 20, -30, max)).toEqual({ w: 360, h: 166 });
    expect(dragLogSize(LOG_DEFAULT_SIZE, -500, 500, max)).toEqual(LOG_MIN_SIZE);
    expect(dragLogSize(LOG_DEFAULT_SIZE, 5000, -5000, max)).toEqual(max);
  });
  it('방향키 8px 조절, 다른 키는 무시', () => {
    expect(keyLogSize(LOG_DEFAULT_SIZE, 'ArrowRight', max)).toEqual({ w: 348, h: 136 });
    expect(keyLogSize(LOG_DEFAULT_SIZE, 'ArrowUp', max)).toEqual({ w: 340, h: 144 });
    expect(keyLogSize(LOG_DEFAULT_SIZE, 'ArrowDown', max)).toEqual({ w: 340, h: 128 });
    expect(keyLogSize(LOG_DEFAULT_SIZE, 'a', max)).toBeNull();
  });
});

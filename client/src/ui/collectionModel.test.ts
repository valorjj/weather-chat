import { describe, expect, it } from 'vitest';
import type { CollectionResponse, RewardInfo, TrinketInfo } from '../protocol';
import { placeholderPixels, trinketBob, trinketPosition, trinketUrl, isTrinketKey } from '../game/trinkets';
import {
  PAGE_SIZE, buildCells, cellDetail, pageCount, pageSlice, cleanCodeInput, codeDisplay, MASKED_CODE, countLabel, giftNext, giftText, nextCarried, transferErrorText,
} from './collectionModel';

const T = (key: string, name: string): TrinketInfo => ({ key, name, desc: `${name} 설명`, group: 'common' });
const data = (owned: string[]): CollectionResponse => ({
  catalog: [T('a', '가'), T('b', '나'), T('c', '다')],
  owned: Object.fromEntries(owned.map((k) => [k, { count: 1, first_at: 1 }])),
  owned_count: owned.length, total: 3, granted_today: 1, daily_limit: 3,
});

describe('수집첩 칸', () => {
  it('못 받은 칸은 이름을 숨기고 받은 칸만 든 표시를 갖는다', () => {
    const cells = buildCells(data(['a', 'c']), 'c');
    expect(cells.map((c) => [c.key, c.owned, c.name, c.carried])).toEqual([
      ['a', true, '가', false], ['b', false, '???', false], ['c', true, '다', true],
    ]);
  });
  it('안 가진 소품은 든 것으로 표시하지 않는다(저장값이 어긋나도)', () => {
    expect(buildCells(data(['a']), 'b').some((c) => c.carried)).toBe(false);
  });
  it('받은 개수 표시', () => { expect(countLabel(data(['a', 'b']))).toBe('2/3'); });
  it('칸 설명: 받은 칸은 들고 다니기/내려놓기, 못 받은 칸은 동작 없음, 초대 방은 동작 없음', () => {
    const cells = buildCells(data(['a', 'b']), 'a');
    const info = data([]).catalog;
    expect(cellDetail(cells[0]!, info[0], true).action).toBe('drop');
    expect(cellDetail(cells[1]!, info[1], true).action).toBe('carry');
    expect(cellDetail(cells[2]!, info[2], true)).toMatchObject({ action: null, title: '???' });
    expect(cellDetail(cells[1]!, info[1], false).action).toBeNull();
    expect(cellDetail(null, undefined, true).action).toBeNull();
  });
  it('들고 다니기 토글', () => {
    expect(nextCarried(null, 'a')).toBe('a');
    expect(nextCarried('a', 'a')).toBeNull();
    expect(nextCarried('a', 'b')).toBe('b');
  });
});

describe('쪽 넘김', () => {
  it('24칸씩, 소품이 늘면 쪽만 늘어난다(72종 = 3쪽)', () => {
    expect(PAGE_SIZE).toBe(24);
    expect([0, 1, 24, 25, 48, 72, 73].map(pageCount)).toEqual([1, 1, 1, 2, 2, 3, 4]);
    const items = Array.from({ length: 72 }, (_, i) => i);
    expect(pageSlice(items, 0)).toHaveLength(24);
    expect(pageSlice(items, 2)[0]).toBe(48);
    expect(pageSlice(items, 3)).toEqual([]);
  });
  it('받은 개수는 전체 기준', () => {
    expect(countLabel({ owned_count: 7, total: 72 })).toBe('7/72');
  });
});

describe('선물 상자', () => {
  it('닫힘 → 여는 중 → 열림, 중복 누름 무시', () => {
    let p = giftNext('closed', 'done');
    expect(p).toBe('closed');
    p = giftNext(p, 'press');
    expect(p).toBe('opening');
    expect(giftNext(p, 'press')).toBe('opening');
    p = giftNext(p, 'done');
    expect(p).toBe('open');
    expect(giftNext(p, 'press')).toBe('open');
  });
  const granted = (is_new: boolean): RewardInfo => ({ status: 'granted', trinket: T('a', '붕어빵'), is_new, granted_today: 2, daily_limit: 3, owned_count: 5, total: 24 });
  it('처음 받은 소품만 NEW!', () => {
    expect(giftText(granted(true))).toMatchObject({ headline: '붕어빵', badge: 'NEW!', today: '오늘 2/3번째 선물' });
    expect(giftText(granted(false)).badge).toBeNull();
  });
  it('4번째 제보 문구', () => {
    const done: RewardInfo = { status: 'daily_done', message: '오늘 선물은 다 받았어요, 내일 또 만나요', granted_today: 3, daily_limit: 3, owned_count: 5, total: 24 };
    expect(giftText(done).headline).toBe('오늘 선물은 다 받았어요, 내일 또 만나요');
  });
});

describe('내 코드·코드 입력', () => {
  it('내 코드는 가려 두고 보기를 눌러야 보인다', () => {
    expect(codeDisplay('KIWI-7Q3M-K9XD-FROST', false)).toBe(MASKED_CODE);
    expect(codeDisplay('KIWI-7Q3M-K9XD-FROST', true)).toBe('KIWI-7Q3M-K9XD-FROST');
    expect(codeDisplay(null, true)).toContain('첫 선물');
  });
  it('입력 정리', () => {
    expect(cleanCodeInput('  kiwi 7q3m k9xd frost ')).toBe('KIWI-7Q3M-K9XD-FROST');
    expect(cleanCodeInput('x'.repeat(100)).length).toBe(40);
  });
  it('오류 문구', () => {
    expect(transferErrorText(404, null)).toContain('새 코드');
    expect(transferErrorText(429, 600)).toContain('10분');
    expect(transferErrorText(0, null)).toContain('연결');
  });
});

describe('소품 그림·움직임', () => {
  const KEYS = ['bungeoppang', 'sweet_potato', 'hand_warmer', 'tangerine', 'hoppang', 'snowman', 'mittens', 'hot_cocoa', 'hotteok', 'fishcake',
    'raincoat', 'rain_boots', 'clear_umbrella', 'rainbow', 'snowflake', 'rubber_duck', 'coffee', 'paw_print', 'clover', 'balloon', 'konpeito', 'tiny_pot', 'lucky_coin', 'paper_plane'];
  it('에셋 키 24종은 모두 키 형식이고 경로가 규칙대로다', () => {
    expect(KEYS).toHaveLength(24);
    expect(KEYS.every(isTrinketKey)).toBe(true);
    expect(trinketUrl('coffee')).toBe('/assets/trinkets/coffee.png');
    expect(isTrinketKey('../x')).toBe(false);
  });
  it('자리표시: 16x16, 같은 키는 같은 그림, 키마다 다른 그림, 비어 있지 않음', () => {
    const sig = (k: string) => JSON.stringify(placeholderPixels(k));
    const all = KEYS.map((k) => placeholderPixels(k));
    expect(all.every((g) => g.length === 16 && g.every((r) => r.length === 16))).toBe(true);
    expect(all.every((g) => g.flat().filter(Boolean).length > 20)).toBe(true);
    expect(sig('coffee')).toBe(sig('coffee'));
    expect(new Set(KEYS.map(sig)).size).toBe(24);
  });
  it('둥둥: 정수 ±2px 안, 주기적, 움직임 줄이기면 0', () => {
    for (let t = 0; t < 4000; t += 50) {
      const b = trinketBob(t, false);
      expect(Number.isInteger(b) && Math.abs(b) <= 2).toBe(true);
      expect(trinketBob(t, true)).toBe(0);
    }
    expect(trinketBob(0, false)).toBe(trinketBob(1800, false));
    expect(new Set([0, 450, 900, 1350].map((t) => trinketBob(t, false))).size).toBeGreaterThan(1);
  });
  it('위치는 머리 꼭대기·몸 x 기준(걷기·앉기 같은 규칙)', () => {
    const a = trinketPosition(100, 20, 0, true);
    expect(a.x).toBeGreaterThan(100);
    expect(a.y).toBeGreaterThan(20);
    expect(trinketPosition(100, 40, 0, true).y - a.y).toBe(20);
  });
});

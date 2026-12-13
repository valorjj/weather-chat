import { describe, expect, it } from 'vitest';
import type { NoteInfo } from '../protocol';
import {
  CARD_CLOSED, NOTE_MAX, NoteBoard, cardDismiss, cardOnRemoved, cardOnTile, cardPin, draftState, heartText, newsText, rejectText, timeAgo,
  writeBlock, type WriteEnv,
} from './notes';
import { HEART_ROWS, NOTE_ROWS, STAMP_ROWS, labelPixels, notePixels } from './notePixels';

const note = (id: number, x: number, y: number, extra: Partial<NoteInfo> = {}): NoteInfo => ({ id, x, y, text: `쪽지 ${id}`, likes: 0, mine: false, liked: false, created_at: 1000, ...extra });

describe('NoteBoard', () => {
  it('reset·upsert·remove·칸 조회', () => {
    const b = new NoteBoard();
    b.reset([note(1, 2, 3), note(2, 4, 5)]);
    expect(b.size).toBe(2);
    expect(b.at(2, 3)?.id).toBe(1);
    expect(b.at(0, 0)).toBeUndefined();
    b.upsert(note(3, 0, 0));
    b.upsert(note(3, 0, 0, { text: '바뀜' })); // 같은 id 는 덮어쓴다(입장 직후 방송과 목록이 겹쳐도 한 장)
    expect(b.size).toBe(3);
    expect(b.get(3)?.text).toBe('바뀜');
    expect(b.remove(1)?.id).toBe(1);
    expect(b.remove(1)).toBeUndefined();
    b.reset();
    expect(b.size).toBe(0);
  });
  it('공감 수: 내 공감 여부는 있을 때만 바꾸고, 음수는 0', () => {
    const b = new NoteBoard();
    b.reset([note(1, 0, 0, { liked: true, likes: 2 })]);
    expect(b.setLikes(1, 3)).toMatchObject({ likes: 3, liked: true }); // 남이 눌렀을 때: liked 유지
    expect(b.setLikes(1, 2, false)).toMatchObject({ likes: 2, liked: false });
    expect(b.setLikes(1, -4)?.likes).toBe(0);
    expect(b.setLikes(9, 1)).toBeUndefined();
  });
});

describe('heartText', () => {
  it('0 이하는 그리지 않고 99 넘으면 99+', () => {
    expect(heartText(0)).toBeNull();
    expect(heartText(-1)).toBeNull();
    expect(heartText(Number.NaN)).toBeNull();
    expect(heartText(1)).toBe('1');
    expect(heartText(99)).toBe('99');
    expect(heartText(100)).toBe('99+');
  });
});

describe('draftState', () => {
  it('서버와 같이 공백을 정리하고 코드 포인트로 센다', () => {
    expect(draftState('  오늘  바람   차요 ')).toEqual({ text: '오늘 바람 차요', count: 8, ok: true });
    expect(draftState('   ').ok).toBe(false);
    expect(draftState('가'.repeat(NOTE_MAX)).ok).toBe(true);
    expect(draftState('가'.repeat(NOTE_MAX + 1)).ok).toBe(false);
    expect(draftState('😀'.repeat(NOTE_MAX)).count).toBe(NOTE_MAX); // 이모지도 1자
  });
});

describe('writeBlock', () => {
  const env = (o: Partial<WriteEnv> = {}): WriteEnv => ({
    welcomed: true, role: 'player', invite: false, sitting: false, tile: { x: 2, y: 2 },
    blocked: () => false, canSit: () => false, noteAt: () => undefined, ...o,
  });
  it('놓을 수 있는 자리는 null', () => { expect(writeBlock(env())).toBeNull(); });
  it('초대 방·입장 전·관람·앉음·앉는 자리·벽·이미 있는 쪽지를 막는다', () => {
    expect(writeBlock(env({ invite: true }))).toMatch(/초대 방/);
    expect(writeBlock(env({ welcomed: false }))).toMatch(/입장/);
    expect(writeBlock(env({ tile: null }))).toMatch(/입장/);
    expect(writeBlock(env({ role: 'spectator' }))).toMatch(/관람/);
    expect(writeBlock(env({ sitting: true }))).toMatch(/앉는 자리/);
    expect(writeBlock(env({ canSit: () => true }))).toMatch(/앉는 자리/);
    expect(writeBlock(env({ blocked: () => true }))).toMatch(/여기에는/);
    expect(writeBlock(env({ noteAt: () => note(1, 2, 2) }))).toMatch(/이미 쪽지/);
  });
  it('초대 방이 다른 이유보다 먼저(초대 방에서는 이유와 상관없이 못 씀)', () => {
    expect(writeBlock(env({ invite: true, welcomed: false }))).toMatch(/초대 방/);
  });
});

describe('문구', () => {
  it('거절 사유마다 문구가 있고 모르는 사유는 일반 문구', () => {
    expect(rejectText('daily_limit')).toBe('오늘 쪽지는 3장을 다 썼어요. 내일 또 남겨 주세요');
    expect(rejectText('banned')).toMatch(/쓸 수 없는 표현/);
    expect(rejectText('zzz' as never)).toBe(rejectText('error'));
  });
  it('공감 소식', () => { expect(newsText(3)).toBe('내 쪽지에 3명이 공감했어요'); });
  it('timeAgo', () => {
    expect(timeAgo(1000, 1000_000)).toBe('방금');
    expect(timeAgo(1000, 1000_000 + 59_000)).toBe('방금');
    expect(timeAgo(1000, 1000_000 + 60_000)).toBe('1분 전');
    expect(timeAgo(1000, 1000_000 + 3600_000)).toBe('1시간 전');
    expect(timeAgo(1000, 1000_000 + 23 * 3600_000 + 59 * 60_000)).toBe('23시간 전');
    expect(timeAgo(5000, 1000_000)).toBe('방금'); // 시계가 어긋나 미래여도
  });
});

describe('펼친 쪽지 창 상태', () => {
  it('쪽지 칸에 서면 열리고 떠나면 닫힌다', () => {
    let s = cardOnTile(CARD_CLOSED, 7);
    expect(s).toEqual({ id: 7, pinned: false, dismissed: null });
    s = cardOnTile(s, 7); // 같은 칸 다시 계산: 그대로
    expect(s.id).toBe(7);
    s = cardOnTile(s, null);
    expect(s).toEqual(CARD_CLOSED);
  });
  it('다른 쪽지 칸으로 가면 그 쪽지로 바뀐다', () => {
    expect(cardOnTile({ id: 7, pinned: false, dismissed: null }, 8).id).toBe(8);
  });
  it('서서 닫으면(Esc·바깥) 그 칸에서는 다시 열리지 않고, 떠났다 오면 열린다', () => {
    let s = cardOnTile(CARD_CLOSED, 7);
    s = cardDismiss(s, 7);
    expect(s).toEqual({ id: null, pinned: false, dismissed: 7 });
    expect(cardOnTile(s, 7).id).toBeNull();
    s = cardOnTile(s, null);
    expect(s).toEqual(CARD_CLOSED);
    expect(cardOnTile(s, 7).id).toBe(7);
  });
  it('눌러서 연 창은 걸어가도 유지되고, 다른 쪽지 위에 서면 바뀐다', () => {
    let s = cardPin(CARD_CLOSED, 7);
    expect(cardOnTile(s, null)).toEqual(s);
    expect(cardOnTile(s, 7)).toEqual(s);
    s = cardOnTile(s, 8);
    expect(s).toEqual({ id: 8, pinned: false, dismissed: null });
  });
  it('멀리서 눌러 연 창을 닫고 나중에 그 칸에 서면 열린다(서서 닫은 것이 아니므로)', () => {
    const s = cardDismiss(cardPin(CARD_CLOSED, 7), null);
    expect(s).toEqual(CARD_CLOSED);
    expect(cardOnTile(s, 7).id).toBe(7);
  });
  it('이미 닫힌 상태에서 닫기는 그대로, 사라진 쪽지는 창도 닫는다', () => {
    expect(cardDismiss(CARD_CLOSED, 3)).toEqual(CARD_CLOSED);
    expect(cardOnRemoved({ id: 7, pinned: true, dismissed: null }, 7)).toEqual(CARD_CLOSED);
    expect(cardOnRemoved({ id: 7, pinned: true, dismissed: null }, 9).id).toBe(7);
    expect(cardOnRemoved({ id: null, pinned: false, dismissed: 7 }, 7).dismissed).toBeNull();
  });
});

describe('도트 그림', () => {
  it('종이·도장·하트는 모든 줄 폭이 같고 16·12·7 이하', () => {
    for (const [rows, w] of [[NOTE_ROWS, 16], [STAMP_ROWS, 12], [HEART_ROWS, 7]] as const) {
      expect(new Set(rows.map((r) => r.length))).toEqual(new Set([w]));
    }
    expect(NOTE_ROWS).toHaveLength(16);
  });
  it('내 쪽지는 남의 쪽지와 색이 다르고 모양(투명 칸)은 같다', () => {
    const a = notePixels(false), b = notePixels(true);
    expect(a.map((r) => r.map((c) => c === null))).toEqual(b.map((r) => r.map((c) => c === null)));
    expect(a[6]![5]).not.toBe(b[6]![5]);
  });
  it('하트+숫자 표: 숫자 자릿수만큼 가로가 늘고 높이는 일정, 가장 넓은 값은 99+', () => {
    const w = (t: string): number => labelPixels(t)[0]!.length;
    expect(labelPixels('3')).toHaveLength(8);
    expect(w('3')).toBe(7 + 1 + 3 + 2);
    expect(w('12')).toBe(w('3') + 4);
    expect(w('99+')).toBe(w('3') + 8);
    expect(labelPixels('99+').every((r) => r.length === w('99+'))).toBe(true);
    expect(w('99+')).toBeLessThanOrEqual(24); // 맵 칸(16px) 폭의 1.5배 안쪽
  });
});

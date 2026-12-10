import { describe, expect, it } from 'vitest';
import { MoveSync } from './moveSync';

describe('MoveSync', () => {
  it('처음 epoch는 0이고 첫 거부(1)를 적용한다', () => {
    const s = new MoveSync();
    expect(s.current).toBe(0);
    expect(s.shouldApply(1)).toBe(true);
    expect(s.current).toBe(1);
  });
  it('같은·옛 epoch의 거부는 무시한다(지연으로 뒤늦게 도착한 중복)', () => {
    const s = new MoveSync();
    s.shouldApply(1);
    expect(s.shouldApply(1)).toBe(false);
    expect(s.shouldApply(0)).toBe(false);
    expect(s.current).toBe(1);
  });
  it('더 큰 epoch의 새 거부는 다시 적용한다', () => {
    const s = new MoveSync();
    s.shouldApply(1);
    expect(s.shouldApply(2)).toBe(true);
    expect(s.current).toBe(2);
  });
  it('epoch가 없는 거부(옛 서버)는 항상 적용하고 epoch를 바꾸지 않는다', () => {
    const s = new MoveSync();
    expect(s.shouldApply(undefined)).toBe(true);
    expect(s.shouldApply(undefined)).toBe(true);
    expect(s.current).toBe(0);
  });
  it('reset하면 새 연결처럼 0부터 다시 시작한다', () => {
    const s = new MoveSync();
    s.shouldApply(3);
    s.reset();
    expect(s.current).toBe(0);
    expect(s.shouldApply(1)).toBe(true);
  });
  it('시나리오: 거부 1건 뒤 이미 보낸 이동 3건의 거부 3개가 연달아 와도 되돌림은 1번', () => {
    const s = new MoveSync();
    // 서버는 첫 거부만 응답하고 옛 epoch 이동은 조용히 버린다. 그래도 옛 서버 호환을 위해 같은 epoch 중복은 무시
    const applied = [1, 1, 1, 1].filter((e) => s.shouldApply(e)).length;
    expect(applied).toBe(1);
  });
});

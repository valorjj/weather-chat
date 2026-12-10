import { describe, expect, it } from 'vitest';
import { AppearanceSender } from './appearanceSender';

function setup() {
  let t = 10_000;
  const sent: number[] = [];
  const timers: { at: number; fn: () => void }[] = [];
  const s = new AppearanceSender<number>(
    (v) => sent.push(v),
    () => t,
    (fn, ms) => { const h = { at: t + ms, fn }; timers.push(h); return h; },
    (h) => { const i = timers.indexOf(h as never); if (i >= 0) timers.splice(i, 1); },
  );
  const advance = (ms: number) => {
    t += ms;
    for (const h of timers.filter((x) => x.at <= t)) { timers.splice(timers.indexOf(h), 1); h.fn(); }
  };
  return { s, sent, advance };
}

describe('AppearanceSender', () => {
  it('처음 값은 바로 보낸다', () => {
    const { s, sent } = setup();
    s.push(1);
    expect(sent).toEqual([1]);
    expect(s.busy).toBe(false);
  });
  it('1.1초 안에 연달아 누르면 마지막 값만 간격을 두고 보낸다', () => {
    const { s, sent, advance } = setup();
    s.push(1);
    advance(200); s.push(2);
    advance(200); s.push(3);
    expect(sent).toEqual([1]);
    expect(s.busy).toBe(true);
    advance(699);
    expect(sent).toEqual([1]);
    advance(1);
    expect(sent).toEqual([1, 3]);
    expect(s.busy).toBe(false);
  });
  it('간격이 지난 뒤엔 다시 바로 보낸다', () => {
    const { s, sent, advance } = setup();
    s.push(1); advance(1100); s.push(2);
    expect(sent).toEqual([1, 2]);
  });
  it('dispose하면 대기 값을 버린다', () => {
    const { s, sent, advance } = setup();
    s.push(1); advance(10); s.push(2);
    s.dispose();
    advance(2000);
    expect(sent).toEqual([1]);
  });
});

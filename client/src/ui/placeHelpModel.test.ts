import { describe, expect, it } from 'vitest';
import { TAB_LABEL } from './placeSearch';
import { PLACE_HELP_ROWS, createHelpController } from './placeHelpModel';

function setup() {
  const log: string[] = [];
  const ctl = createHelpController({
    show: () => log.push('show'), hide: () => log.push('hide'),
    focusInside: () => log.push('in'), focusOpener: () => log.push('opener'),
  });
  return { ctl, log };
}

describe('createHelpController', () => {
  it('opens, moves focus inside, and returns focus to the opener on close', () => {
    const { ctl, log } = setup();
    ctl.open();
    expect(ctl.isOpen()).toBe(true);
    ctl.close();
    expect(ctl.isOpen()).toBe(false);
    expect(log).toEqual(['show', 'in', 'hide', 'opener']);
  });
  it('Escape closes only the help (handled) and is ignored when closed', () => {
    const { ctl, log } = setup();
    expect(ctl.handleKey('Escape')).toBe(false); // 닫혀 있으면 장소 고르기 창이 처리한다
    ctl.open();
    expect(ctl.handleKey('Escape')).toBe(true);
    expect(ctl.isOpen()).toBe(false);
    expect(log.at(-1)).toBe('opener');
  });
  it('keeps Tab focus inside and ignores other keys', () => {
    const { ctl, log } = setup();
    ctl.open();
    expect(ctl.handleKey('Tab')).toBe(true);
    expect(log.filter((l) => l === 'in')).toHaveLength(2);
    expect(ctl.handleKey('a')).toBe(false);
    expect(ctl.isOpen()).toBe(true);
  });
  it('open twice and close twice are idempotent; dispose does not steal focus', () => {
    const { ctl, log } = setup();
    ctl.open(); ctl.open();
    ctl.dispose(); ctl.close();
    expect(log).toEqual(['show', 'in', 'hide']);
  });
});

describe('PLACE_HELP_ROWS', () => {
  const all = PLACE_HELP_ROWS.map((r) => `${r.title} ${r.text}`).join('\n');
  it('uses the real tab names', () => {
    for (const t of [TAB_LABEL.office, TAB_LABEL.station]) expect(all).toContain(t);
    expect(all).toContain(`${TAB_LABEL.seoul} · ${TAB_LABEL.gyeonggi}`);
  });
  it('uses the real button names', () => {
    expect(all).toContain('같이 가기');
    expect(all).toContain('내 위치로');
    expect(all).toContain('강남구 체감날씨');
  });
  it('has no emoji and short lines', () => {
    expect(all).not.toMatch(/\p{Extended_Pictographic}/u);
    for (const r of PLACE_HELP_ROWS) expect(r.text.length).toBeLessThan(60);
  });
});

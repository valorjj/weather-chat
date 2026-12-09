import { describe, expect, it } from 'vitest';
import { decideShortcut, reportShortcutLabel, type ShortcutContext, type ShortcutKey } from './shortcuts';

const key = (k: string, mods: Partial<ShortcutKey> = {}): ShortcutKey => ({ key: k, ctrlKey: false, metaKey: false, altKey: false, ...mods });
const ctx = (c: Partial<ShortcutContext> = {}): ShortcutContext =>
  ({ touch: false, welcomed: true, role: 'player', focus: 'none', modal: 'none', ...c });

describe('/ → chat focus', () => {
  it('focuses chat for a joined player with nothing focused', () => {
    expect(decideShortcut(key('/'), ctx())).toBe('focus-chat');
  });
  it('is a normal character while typing anywhere or in a modal', () => {
    expect(decideShortcut(key('/'), ctx({ focus: 'chat' }))).toBe('none');
    expect(decideShortcut(key('/'), ctx({ focus: 'field' }))).toBe('none');
    expect(decideShortcut(key('/'), ctx({ modal: 'report' }))).toBe('none');
  });
  it('does nothing before joining, for spectators, with modifiers, on touch, or during IME', () => {
    expect(decideShortcut(key('/'), ctx({ welcomed: false, role: null }))).toBe('none');
    expect(decideShortcut(key('/'), ctx({ role: 'spectator' }))).toBe('none');
    expect(decideShortcut(key('/', { metaKey: true }), ctx())).toBe('none');
    expect(decideShortcut(key('/'), ctx({ touch: true }))).toBe('none');
    expect(decideShortcut(key('/', { isComposing: true }), ctx())).toBe('none');
  });
});

describe('Cmd/Ctrl/Alt+Enter → report', () => {
  it.each([{ metaKey: true }, { ctrlKey: true }, { altKey: true }])('opens the modal with %o', (m) => {
    expect(decideShortcut(key('Enter', m), ctx())).toBe('open-report');
  });
  it('opens from the chat input and for spectators', () => {
    expect(decideShortcut(key('Enter', { ctrlKey: true }), ctx({ focus: 'chat' }))).toBe('open-report');
    expect(decideShortcut(key('Enter', { ctrlKey: true }), ctx({ role: 'spectator' }))).toBe('open-report');
  });
  it('plain Enter is not a shortcut', () => {
    expect(decideShortcut(key('Enter'), ctx())).toBe('none');
  });
  it('does nothing before joining or in the join modal', () => {
    expect(decideShortcut(key('Enter', { ctrlKey: true }), ctx({ welcomed: false, role: null }))).toBe('none');
    expect(decideShortcut(key('Enter', { ctrlKey: true }), ctx({ modal: 'other', focus: 'field' }))).toBe('none');
  });
  it('submits when the report modal has a field focused, otherwise nothing', () => {
    expect(decideShortcut(key('Enter', { metaKey: true }), ctx({ modal: 'report', focus: 'field' }))).toBe('submit-report');
    expect(decideShortcut(key('Enter', { metaKey: true }), ctx({ modal: 'report', focus: 'none' }))).toBe('none');
  });
  it('ignores touch devices', () => {
    expect(decideShortcut(key('Enter', { ctrlKey: true }), ctx({ touch: true }))).toBe('none');
  });
});

describe('Esc', () => {
  it('closes the report modal', () => {
    expect(decideShortcut(key('Escape'), ctx({ modal: 'report', focus: 'field' }))).toBe('close-report');
  });
  it('never closes the join modal', () => {
    expect(decideShortcut(key('Escape'), ctx({ modal: 'other', focus: 'field' }))).toBe('none');
  });
  it('releases chat focus so arrow keys move the character again', () => {
    expect(decideShortcut(key('Escape'), ctx({ focus: 'chat' }))).toBe('blur-input');
    expect(decideShortcut(key('Escape'), ctx())).toBe('none');
  });
});

describe('reportShortcutLabel', () => {
  it('uses ⌘ on Apple platforms and Ctrl elsewhere', () => {
    expect(reportShortcutLabel('MacIntel')).toBe('⌘+Enter');
    expect(reportShortcutLabel('Win32')).toBe('Ctrl+Enter');
    expect(reportShortcutLabel('')).toBe('Ctrl+Enter');
  });
});

describe('F → 시간대별 예보 창', () => {
  it('opens when nothing is focused and no modal is open (before joining too)', () => {
    expect(decideShortcut(key('f'), ctx())).toBe('open-forecast');
    expect(decideShortcut(key('F'), ctx({ role: 'spectator' }))).toBe('open-forecast');
    expect(decideShortcut(key('ㄹ'), ctx())).toBe('open-forecast');
    expect(decideShortcut({ ...key('Process'), code: 'KeyF' }, ctx())).toBe('open-forecast');
  });
  it('is a plain character while typing or in a modal, and ignores modifiers, touch and IME', () => {
    expect(decideShortcut(key('f'), ctx({ focus: 'chat' }))).toBe('none');
    expect(decideShortcut(key('f'), ctx({ focus: 'field' }))).toBe('none');
    expect(decideShortcut(key('f'), ctx({ modal: 'report' }))).toBe('none');
    expect(decideShortcut(key('f'), ctx({ modal: 'other' }))).toBe('none');
    expect(decideShortcut(key('f', { metaKey: true }), ctx())).toBe('none');
    expect(decideShortcut(key('f'), ctx({ touch: true }))).toBe('none');
    expect(decideShortcut(key('f', { isComposing: true }), ctx())).toBe('none');
  });
});

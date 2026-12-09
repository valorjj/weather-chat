import { describe, expect, it } from 'vitest';
import { CHARACTER_COLOR_KEY, CHARACTER_KIND_KEY, loadCharacterColor, loadCharacterKind, saveCharacterColor, saveCharacterKind } from './characterKind';

function memory(init: Record<string, string> = {}) {
  const m = new Map(Object.entries(init));
  return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
}

describe('character kind storage', () => {
  it('defaults to m when nothing or garbage is stored', () => {
    expect(loadCharacterKind(memory())).toBe('m');
    expect(loadCharacterKind(memory({ [CHARACTER_KIND_KEY]: 'x' }))).toBe('m');
    expect(loadCharacterKind(undefined)).toBe('m');
  });

  it('round-trips f', () => {
    const s = memory();
    saveCharacterKind('f', s);
    expect(loadCharacterKind(s)).toBe('f');
  });

  it('survives a throwing store', () => {
    const bad = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    expect(loadCharacterKind(bad)).toBe('m');
    expect(() => saveCharacterKind('f', bad)).not.toThrow();
  });
});

describe('character color storage (ADR-047)', () => {
  it('is null when nothing or invalid is stored', () => {
    expect(loadCharacterColor(memory())).toBeNull();
    for (const v of ['8', '-1', 'x', '', '1.5']) expect(loadCharacterColor(memory({ [CHARACTER_COLOR_KEY]: v }))).toBeNull();
    expect(loadCharacterColor(undefined)).toBeNull();
  });

  it('round-trips 0..7 including 0', () => {
    for (const c of [0, 3, 7]) {
      const s = memory();
      saveCharacterColor(c, s);
      expect(loadCharacterColor(s)).toBe(c);
    }
  });

  it('survives a throwing store', () => {
    const bad = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    expect(loadCharacterColor(bad)).toBeNull();
    expect(() => saveCharacterColor(2, bad)).not.toThrow();
  });
});

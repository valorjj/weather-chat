import { describe, expect, it } from 'vitest';
import { CHARACTER_KIND_KEY, loadCharacterKind, saveCharacterKind } from './characterKind';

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

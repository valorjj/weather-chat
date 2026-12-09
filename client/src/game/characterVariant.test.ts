import { describe, expect, it } from 'vitest';
import { CHARACTER_VARIANTS } from '../assets/manifest';
import { characterVariant, playerVariant } from './characterVariant';

describe('characterVariant', () => {
  it('uses the 4-hex tag modulo the variant count', () => {
    expect(characterVariant('비오는날#0000')).toBe(0);
    expect(characterVariant('비오는날#0001')).toBe(1);
    expect(characterVariant('a#0009')).toBe(9 % CHARACTER_VARIANTS);
    expect(characterVariant('a#ffff')).toBe(0xffff % CHARACTER_VARIANTS);
    expect(characterVariant('a#3f2a')).toBe(0x3f2a % CHARACTER_VARIANTS);
  });

  it('is case-insensitive for the tag', () => {
    expect(characterVariant('x#ABCD')).toBe(characterVariant('x#abcd'));
  });

  it('depends only on the tag, not the nickname', () => {
    expect(characterVariant('가#1a2b')).toBe(characterVariant('나나나#1a2b'));
  });

  it('falls back to a name hash without a valid tag', () => {
    for (const name of ['', '민수', 'abc#12', 'abc#12345', 'abc#zzzz', '#', 'hello world']) {
      const v = characterVariant(name);
      expect(Number.isInteger(v)).toBe(true);
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(CHARACTER_VARIANTS);
    }
    expect(characterVariant('민수')).not.toBe(characterVariant('민수') + 1);
  });

  it('is deterministic and always within range', () => {
    for (let i = 0; i < 2000; i++) {
      const tagged = `n${i}#${(i * 37 % 65536).toString(16).padStart(4, '0')}`;
      const plain = `user-${i}`;
      for (const name of [tagged, plain]) {
        const v = characterVariant(name);
        expect(v).toBe(characterVariant(name));
        expect(v).toBeGreaterThanOrEqual(0);
        expect(v).toBeLessThan(CHARACTER_VARIANTS);
      }
    }
  });

  it('spreads tags over every variant', () => {
    const seen = new Set<number>();
    for (let t = 0; t < 64; t++) seen.add(characterVariant(`x#${t.toString(16).padStart(4, '0')}`));
    expect(seen.size).toBe(CHARACTER_VARIANTS);
  });
});

describe('playerVariant (ADR-047)', () => {
  it('uses the server color when valid, including 0', () => {
    expect(playerVariant({ nickname: 'a#0001', color: 0 })).toBe(0);
    expect(playerVariant({ nickname: 'a#0001', color: 7 })).toBe(7);
  });
  it('falls back to the nickname tag when color is null, missing or out of range', () => {
    const auto = characterVariant('a#0005');
    for (const color of [null, undefined, 8, -1, 1.5]) expect(playerVariant({ nickname: 'a#0005', color })).toBe(auto);
  });
});

import { describe, expect, it } from 'vitest';
import { NO_OUTFIT } from '../game/wardrobe';
import { OUTFIT_KEY, loadOutfit, saveOutfit } from './outfit';

class Mem {
  m = new Map<string, string>();
  getItem(k: string) { return this.m.get(k) ?? null; }
  setItem(k: string, v: string) { this.m.set(k, v); }
}
const full = { hair: null, top: 'top_padding', bottom: 'bottom_shorts', hat: 'hat_beanie', face: null, bag: 'bag_briefcase' };

describe('옷차림 기억', () => {
  it('저장한 값을 복원한다', () => {
    const s = new Mem();
    saveOutfit(full, s);
    expect(loadOutfit('m', s)).toEqual(full);
  });
  it('성별에 안 맞는 옷은 복원 때 되돌린다', () => {
    const s = new Mem();
    saveOutfit(full, s);
    expect(loadOutfit('f', s)).toEqual({ ...full, bottom: null });
  });
  it('없거나 손상된 값은 기본으로', () => {
    const s = new Mem();
    expect(loadOutfit('m', s)).toEqual(NO_OUTFIT);
    for (const bad of ['{', 'null', '123', '"x"', '[]', '{"top":5,"hat":"zzz"}']) {
      s.setItem(OUTFIT_KEY, bad);
      expect(loadOutfit('m', s), bad).toEqual(NO_OUTFIT);
    }
  });
  it('저장소가 막혀도 예외 없이 동작', () => {
    const boom = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    expect(() => saveOutfit(full, boom)).not.toThrow();
    expect(loadOutfit('m', boom)).toEqual(NO_OUTFIT);
    expect(() => saveOutfit(full, undefined)).not.toThrow();
    expect(loadOutfit('m', undefined)).toEqual(NO_OUTFIT);
  });
});

import { describe, expect, it } from 'vitest';
import { CARRIED_KEY, COLLECTION_KEY, ensureCollectionKey, isCollectionKey, loadCarried, newCollectionKey, peekCollectionKey, saveCarried } from './collectionKey';

class Mem { m = new Map<string, string>(); getItem(k: string) { return this.m.get(k) ?? null; } setItem(k: string, v: string) { this.m.set(k, v); } }

describe('수집첩 열쇠', () => {
  it('충분히 길고 URL 안전한 무작위 값(43자, 매번 다름)', () => {
    const a = newCollectionKey(), b = newCollectionKey();
    expect(a).toMatch(/^[A-Za-z0-9_-]{43}$/);
    expect(a).not.toBe(b);
    expect(isCollectionKey(a)).toBe(true);
    expect(isCollectionKey('short')).toBe(false);
  });
  it('없으면 한 번만 만들고 그대로 쓴다', () => {
    const s = new Mem();
    expect(peekCollectionKey(s)).toBeNull();
    const k = ensureCollectionKey(s);
    expect(s.getItem(COLLECTION_KEY)).toBe(k);
    expect(ensureCollectionKey(s)).toBe(k);
  });
  it('손상된 저장값은 무시하고 새로 만든다', () => {
    const s = new Mem();
    s.setItem(COLLECTION_KEY, 'x y');
    expect(peekCollectionKey(s)).not.toBe('x y');
  });
  it('저장소를 못 써도 이 탭 안에서는 같은 열쇠', () => {
    const broken = { getItem: () => { throw new Error('x'); }, setItem: () => { throw new Error('x'); } };
    const k = ensureCollectionKey(broken);
    expect(ensureCollectionKey(broken)).toBe(k);
  });
  it('들고 다니는 소품 기억: 형식이 틀리면 빈손', () => {
    const s = new Mem();
    saveCarried('coffee', s);
    expect(loadCarried(s)).toBe('coffee');
    s.setItem(CARRIED_KEY, '../etc');
    expect(loadCarried(s)).toBeNull();
    saveCarried(null, s);
    expect(loadCarried(s)).toBeNull();
  });
});

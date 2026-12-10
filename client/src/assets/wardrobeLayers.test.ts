import { existsSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { WARDROBE_PARTS, wardrobeUrl } from './manifest';
import { LAYER_ASSETS, itemByKey } from '../game/wardrobe';

// 클라이언트 tsconfig는 @types/node 없이 빌드하므로 이 파일은 tsc 대상에서 제외한다(assets 테스트와 같음)
describe('wardrobe LAYER_ASSETS', () => {
  it('LAYER_ASSETS가 public/assets/wardrobe 폴더의 실제 파일과 같다(에셋 추가 시 한 줄 갱신 누락 방지)', () => {
    const root = resolve(__dirname, '../../public/assets/wardrobe');
    const found: Record<string, string[]> = {};
    for (const part of WARDROBE_PARTS) {
      for (const f of readdirSync(resolve(root, part))) {
        const m = /^(.+)_([mf])\.png$/.exec(f);
        if (m) (found[m[1]] ??= []).push(m[2]);
      }
    }
    const norm = (o: Record<string, readonly string[]>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, [...v].sort()]).sort());
    expect(norm(found)).toEqual(norm(LAYER_ASSETS));
    for (const [key, kinds] of Object.entries(LAYER_ASSETS)) {
      const it = itemByKey(key)!;
      expect(it, key).toBeDefined();
      for (const k of kinds) {
        expect(existsSync(resolve(__dirname, '../../public', wardrobeUrl(it.part, key, k).slice(1))), `${key} ${k}`).toBe(true);
        expect(existsSync(resolve(__dirname, '../../public', wardrobeUrl(it.part, key, k, true).slice(1))), `${key} ${k} sit`).toBe(true);
      }
    }
  });
});

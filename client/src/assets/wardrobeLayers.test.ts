import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { CHARACTER_VARIANTS, WARDROBE_PARTS, characterSitBackUrl, characterSitUrl, characterUrl, wardrobeUrl } from './manifest';
import { HAIR_CLIPPED_BY_HAT, LAYER_ASSETS, WARDROBE_ITEMS, itemByKey } from '../game/wardrobe';

// 클라이언트 tsconfig는 @types/node 없이 빌드하므로 이 파일은 tsc 대상에서 제외한다(assets 테스트와 같음)
describe('wardrobe LAYER_ASSETS', () => {
  it('LAYER_ASSETS가 public/assets/wardrobe 폴더의 실제 파일과 같다(에셋 추가 시 한 줄 갱신 누락 방지)', () => {
    const root = resolve(__dirname, '../../public/assets/wardrobe');
    const found: Record<string, string[]> = {};
    for (const part of WARDROBE_PARTS.filter((p) => p !== 'hair')) { // 헤어스타일은 옷 레이어가 아니라 characters/<스타일>/ 몸 시트(아래 테스트)
      for (const f of readdirSync(resolve(root, part))) {
        const m = /^(.+)_([mf])\.png$/.exec(f);
        if (m) (found[m[1]] ??= []).push(m[2]);
      }
    }
    const norm = (o: Record<string, readonly string[]>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, [...v].sort()]).sort());
    expect(norm(found)).toEqual(norm(Object.fromEntries(Object.entries(LAYER_ASSETS).filter(([k]) => itemByKey(k)?.part !== 'hair'))));
    for (const [key, kinds] of Object.entries(LAYER_ASSETS)) {
      const it = itemByKey(key)!;
      expect(it, key).toBeDefined();
      if (it.part === 'hair') continue;
      for (const k of kinds) {
        expect(existsSync(resolve(__dirname, '../../public', wardrobeUrl(it.part, key, k).slice(1))), `${key} ${k}`).toBe(true);
        expect(existsSync(resolve(__dirname, '../../public', wardrobeUrl(it.part, key, k, true).slice(1))), `${key} ${k} sit`).toBe(true);
      }
    }
  });
});

describe('헤어스타일 몸 시트 (T86, ADR-171)', () => {
  const pub = resolve(__dirname, '../../public');
  const png = (url: string) => {
    const b = readFileSync(resolve(pub, url.slice(1)));
    return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
  };
  const hairKeys = WARDROBE_ITEMS.filter((i) => i.part === 'hair').map((i) => i.key);

  it('characters/ 아래 스타일 폴더가 헤어 목록(+ 모자용 변형)과 정확히 같다', () => {
    const want = [...hairKeys, ...[...HAIR_CLIPPED_BY_HAT].map((k) => `${k}_hat`)].sort();
    const dirs = readdirSync(resolve(pub, 'assets/characters'), { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).sort();
    expect(dirs).toEqual(want);
  });

  it('스타일마다 성별 1종 x 머리색 8종 x (시트 112x128 · 앉기 16x32 · 뒷앉기 16x32)가 있다', () => {
    for (const key of hairKeys) {
      const kinds = LAYER_ASSETS[key];
      expect(kinds, key).toHaveLength(1);
      const ids = HAIR_CLIPPED_BY_HAT.has(key) ? [key, `${key}_hat`] : [key];
      for (const id of ids) {
        for (let v = 0; v < CHARACTER_VARIANTS; v++) {
          expect(png(characterUrl(kinds[0], v, id)), `${id} ${v}`).toEqual({ w: 112, h: 128 });
          expect(png(characterSitUrl(kinds[0], v, id)), `${id} ${v} sit`).toEqual({ w: 16, h: 32 });
          expect(png(characterSitBackUrl(kinds[0], v, id)), `${id} ${v} sit_n`).toEqual({ w: 16, h: 32 });
        }
      }
    }
  });
});

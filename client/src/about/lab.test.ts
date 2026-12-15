import { describe, expect, it } from 'vitest';
import experiments from '../../../docs/15-experiments.md?raw';
import { EXPERIMENTS, SHOTS } from './labData';

// 숫자의 유일한 출처는 docs/15-experiments.md다. 막대 값이 원문 표 어딘가에 있는지 대조한다.
const norm = (s: string) => s.replace(/,/g, '');
const files = Object.keys(import.meta.glob('../../public/assets/about/*.png', { query: '?url' })).map((f) => f.split('/').pop());

describe('실험 기록 데이터', () => {
  it('모든 막대 값이 15-experiments.md 원문에 나온다', () => {
    const doc = norm(experiments);
    for (const e of EXPERIMENTS) {
      for (const c of e.charts) {
        for (const r of c.rows) {
          for (const b of r.bars) {
            const raw = b.text.replace(/[%건 ]/g, '').split('(')[0]!.split('/')[0]!;
            expect(doc, `${e.id} ${c.title} ${b.name} ${b.text}`).toMatch(new RegExp(`(^|[^\\d.])${raw.replace('.', '\\.')}(ms|%|[^\\d.]|$)`));
            expect(b.value).toBeLessThanOrEqual(c.max);
          }
        }
      }
    }
  });

  it('실험 4개가 있고 운영 반영 표기가 사실과 맞다', () => {
    expect(EXPERIMENTS.map((e) => e.id)).toEqual(['kv', 'nocache', 'prompt', 'output']);
    for (const id of ['prompt', 'output']) expect(EXPERIMENTS.find((e) => e.id === id)!.status).toContain('아직 반영하지 않음');
    for (const e of EXPERIMENTS) expect(e.status).not.toMatch(/적용했|반영했|적용됐|반영됐/);
  });

  it('스크린샷 5장은 파일이 있고 alt·캡션이 채워져 있다', () => {
    expect(SHOTS).toHaveLength(5);
    for (const s of SHOTS) {
      expect(files, s.file).toContain(s.file);
      expect(s.alt.length).toBeGreaterThan(20);
      expect(s.caption.length).toBeGreaterThan(20);
    }
  });
});

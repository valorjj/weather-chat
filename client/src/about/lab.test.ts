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
    const status = (id: string) => EXPERIMENTS.find((e) => e.id === id)!.status;
    // 실험 3(fs5)은 여전히 미반영, 실험 4(지역 필드 제외)만 2026-12-16에 운영 적용 후 다시 쟀다.
    expect(status('prompt')).toContain('아직 반영하지 않음');
    expect(status('output')).toBe('운영 적용(2026-12-16) 후 다시 잰 값');
    for (const e of EXPERIMENTS.filter((x) => x.id !== 'output')) expect(e.status).not.toMatch(/적용했|반영했|적용됐|반영됐|운영 적용/);
  });

  it('실험 4 적용 전·후 값이 15-experiments.md의 해당 절 표와 같다', () => {
    const sec = experiments.slice(experiments.indexOf('## 실험 4 운영 적용(2026-12-16'));
    expect(sec).toContain('## 실험 4 운영 적용(2026-12-16');
    const [, before = '', after = ''] = sec.split(/\*\*적용 (?:전|후)\*\*/);
    // 표 행: | 동시 | 건수 | p50 | p95 | 폴백 | KV | preemption | prefix | TTFT | 프롬프트/출력 |
    const row = (part: string, level: number) => {
      const cells = part.split('\n').find((l) => l.startsWith(`| ${level} |`))!.split('|').map((c) => c.trim());
      return { p50: cells[3]!.replace('ms', ''), out: cells[10]!.split('/')[1]!.trim() };
    };
    const chart = (title: string) => EXPERIMENTS.find((e) => e.id === 'output')!.charts.find((c) => c.title.startsWith(title))!;
    for (const [label, level] of [['동시 1', 1], ['동시 8', 8]] as const) {
      const text = (c: string, bar: 0 | 1) => chart(c).rows.find((r) => r.label === label)!.bars[bar]!.text;
      expect([text('요청당 출력', 0), text('응답 시간', 0)]).toEqual([row(before, level).out, row(before, level).p50]);
      expect([text('요청당 출력', 1), text('응답 시간', 1)]).toEqual([row(after, level).out, row(after, level).p50]);
    }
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

import { describe, expect, it } from 'vitest';
import { allocate, backlogFull, barRatio, faultById, groupMaxOk, landing, summarize } from './resilience';
import { AFTER, BAR_GROUPS, BEFORE, BACKLOG_LIMIT, CHAIRS, FAULTS, GLOSSARY, MAX_VISITORS, STAIRS, VISITOR_PRESETS, WINDOWS } from './resilienceData';

describe('GPU 매표소 배분', () => {
  it('상한 상수는 동시 8 / 대기 16 / 합 24', () => {
    expect([WINDOWS, CHAIRS, BACKLOG_LIMIT]).toEqual([8, 16, 24]);
  });

  it('n명 → 창구 min(n,8), 의자 min(max(n-8,0),16), 나머지는 빠른 창구', () => {
    for (let n = 0; n <= MAX_VISITORS; n++) {
      const a = allocate(n);
      expect(a.windows, `n=${n}`).toBe(Math.min(n, 8));
      expect(a.chairs, `n=${n}`).toBe(Math.min(Math.max(n - 8, 0), 16));
      expect(a.fast, `n=${n}`).toBe(Math.max(n - 24, 0));
      expect(a.windows + a.chairs + a.fast).toBe(n);
    }
  });

  it('경계값: 8, 9, 24, 25, 40', () => {
    expect(allocate(8)).toEqual({ windows: 8, chairs: 0, fast: 0 });
    expect(allocate(9)).toEqual({ windows: 8, chairs: 1, fast: 0 });
    expect(allocate(24)).toEqual({ windows: 8, chairs: 16, fast: 0 });
    expect(allocate(25)).toEqual({ windows: 8, chairs: 16, fast: 1 });
    expect(allocate(40)).toEqual({ windows: 8, chairs: 16, fast: 16 });
  });

  it('줄은 늘어나지 않는다: 창구+의자는 24를 넘지 않는다', () => {
    for (let n = 0; n <= MAX_VISITORS; n++) {
      const a = allocate(n);
      expect(a.windows + a.chairs).toBeLessThanOrEqual(24);
    }
  });

  it('이상한 입력은 0~40으로 맞춘다', () => {
    expect(allocate(-5)).toEqual({ windows: 0, chairs: 0, fast: 0 });
    expect(allocate(Number.NaN).windows).toBe(0);
    expect(allocate(999).fast).toBe(16);
    expect(allocate(3.9).windows).toBe(3);
  });

  it('큐 미처리 24건 이상이면 역압(ADR-174-4)', () => {
    expect(backlogFull(23)).toBe(false);
    expect(backlogFull(24)).toBe(true);
  });

  it('프리셋은 범위 안이고 최대 프리셋은 슬라이더 최대', () => {
    for (const p of VISITOR_PRESETS) expect(p.n).toBeGreaterThanOrEqual(1);
    expect(Math.max(...VISITOR_PRESETS.map((p) => p.n))).toBe(MAX_VISITORS);
  });

  it('요약 문장', () => {
    expect(summarize(12)).toBe('동시 12명: 창구 8/8 · 대기 4/16 · 빠른 창구 0명');
    expect(summarize(40)).toContain('빠른 창구 16명');
  });
});

describe('3단 안전망 계단', () => {
  it('계단은 vLLM → 규칙 정리기 → 기본 카드 순서', () => {
    expect(STAIRS.map((s) => s.node)).toEqual(['vllm', 'rules', 'card']);
  });

  it('모든 경로는 접수에서 시작해 반드시 성공 칸에 착지한다', () => {
    const ids = new Set<string>();
    for (const f of FAULTS) {
      ids.add(f.id);
      expect(f.hops[0]!.node, f.id).toBe('entry');
      expect(landing(f).ok, f.id).toBe(true);
      // 실패 칸 뒤에는 반드시 다음 칸이 있다
      f.hops.forEach((h, i) => {
        if (!h.ok) expect(i, f.id).toBeLessThan(f.hops.length - 1);
      });
      // 계단은 아래로만 내려간다
      const order = ['entry', 'vllm', 'rules', 'card'];
      const idx = f.hops.map((h) => order.indexOf(h.node));
      expect([...idx].sort((a, b) => a - b), f.id).toEqual(idx);
    }
    expect(ids.size).toBe(FAULTS.length);
  });

  it('정상·워커 꺼짐은 1단, 8초 초과·GPU 꺼짐·줄 꽉 참은 2단, 규칙 실패·엉뚱한 답은 3단에 착지', () => {
    const where = (id: string) => landing(faultById(id)).node;
    expect(where('normal')).toBe('vllm');
    expect(where('noworker')).toBe('vllm');
    expect(where('slow')).toBe('rules');
    expect(where('gpudown')).toBe('rules');
    expect(where('busy')).toBe('rules');
    expect(where('norule')).toBe('card');
    expect(where('schema')).toBe('card');
  });

  it('줄이 꽉 차면 AI 칸을 건너뛰고, 엉뚱한 답은 규칙 칸을 건너뛴다', () => {
    expect(faultById('busy').hops.map((h) => h.node)).toEqual(['entry', 'rules']);
    expect(faultById('schema').hops.map((h) => h.node)).toEqual(['entry', 'vllm', 'card']);
  });

  it('모르는 id는 정상으로', () => {
    expect(faultById('???').id).toBe('normal');
  });
});

describe('실측 막대 그래프', () => {
  it('막대는 최대값을 넘지 않고 비율은 0~1', () => {
    for (const g of BAR_GROUPS) {
      expect(groupMaxOk(g), g.id).toBe(true);
      for (const r of g.rows) for (const b of r.bars) expect(barRatio(b.value, g.max)).toBeGreaterThanOrEqual(0);
    }
    expect(barRatio(5, 0)).toBe(0);
    expect(barRatio(20, 10)).toBe(1);
  });

  it('표시 값이 실측 원본과 같다(03-progress 부하 점검 표)', () => {
    const gpu = BAR_GROUPS.find((g) => g.id === 'gpu')!;
    const cell = (label: string, name: string) => gpu.rows.find((r) => r.label === label)!.bars.find((b) => b.name === name)!;
    expect(cell('1건', 'p50').text).toBe('2144');
    expect(cell('8건', 'p50').text).toBe('2555');
    expect(cell('8건', 'p95').text).toBe('2804');
    expect(cell('24건', 'p95').text).toBe('7692');
    for (const g of BAR_GROUPS) for (const r of g.rows) for (const b of r.bars) if (/^[\d.]+$/.test(b.text)) expect(Number(b.text)).toBe(b.value);
    const ws = BAR_GROUPS.find((g) => g.id === 'ws')!;
    expect(ws.rows[0]!.bars[0]!.text).toBe('3.7');
    expect(BAR_GROUPS.find((g) => g.id === 'schema')!.rows[0]!.bars[0]!.value).toBe(100);
  });

  it('모든 그룹에 측정 조건이 있다', () => {
    for (const g of BAR_GROUPS) expect(g.condition.length, g.id).toBeGreaterThan(15);
  });
});

describe('비동기 전/후·용어', () => {
  it('후 흐름은 번호 1~6 순서, 전 흐름은 3칸', () => {
    expect(AFTER.nodes.map((n) => n.n)).toEqual([1, 2, 3, 4, 5, 6]);
    expect(BEFORE.nodes).toHaveLength(3);
  });

  it('요청한 용어를 모두 쉬운 설명과 함께 담는다', () => {
    const terms = GLOSSARY.map((g) => g.term);
    for (const t of ['세마포어', '역압', 'Redis Stream', 'Pub/Sub', '소비자 그룹']) expect(terms).toContain(t);
    for (const g of GLOSSARY) expect(g.plain.length).toBeGreaterThan(15);
  });
});

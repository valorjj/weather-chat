import { describe, expect, it } from 'vitest';
import html from '../../about.html?raw';
import decisions from '../../../docs/04-decisions.md?raw';
import experiments from '../../../docs/15-experiments.md?raw';
import progress from '../../../docs/03-progress.md?raw';
import ci from '../../../.github/workflows/ci.yml?raw';
import vllm from '../../../server/app/harness/providers/vllm.py?raw';
import config from '../../../server/app/config.py?raw';
import reports from '../../../server/app/api/reports.py?raw';
import manager from '../../../server/app/room/manager.py?raw';
import schemaRaw from '../../../server/app/harness/weather_report.schema.json?raw';
import probe from '../../../server/scripts/probe_samples.json?raw';
import { CARDS, CI, GROUND_NAV, INCIDENT, LAYERS, LOBBY_NAV, ROOMS, TESTS } from './engineData';

const serverFiles = Object.keys(import.meta.glob('../../../server/app/**/*.{py,json}', { query: '?url' })).map((f) => f.split('/server/app/')[1]!);

describe('지하 방 순서·앵커·안내판', () => {
  it('방은 B1~B8 순서이고 id가 중복되지 않는다', () => {
    expect(ROOMS.map((r) => r.floor)).toEqual(['B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8']);
    expect(new Set(ROOMS.map((r) => r.id)).size).toBe(ROOMS.length);
  });

  it('안내판 링크(#id)마다 about.html에 같은 id의 방이 있고 화면 순서가 같다', () => {
    let last = -1;
    for (const r of ROOMS) {
      const at = html.indexOf(`<section class="room`);
      expect(at).toBeGreaterThan(-1);
      const m = new RegExp(`<section[^>]*id="${r.id}"[^>]*aria-labelledby="(h-[\\w-]+)"`).exec(html);
      expect(m, r.id).not.toBeNull();
      expect(m!.index, `${r.id} 순서`).toBeGreaterThan(last);
      last = m!.index;
      // 제목 옆에 층수 표시가 붙고 제목이 맞다
      expect(html, r.id).toMatch(new RegExp(`id="${m![1]}"><span class="floor"[^>]*>${r.floor}</span>${r.title}</h2>`));
    }
  });

  it('헤더 차례는 지상 섹션과 기계실 하나뿐이고, 사이드 목차 id도 실제로 있다', () => {
    const toc = /<nav class="wrap toc"[\s\S]*?<\/nav>/.exec(html)![0];
    const hrefs = [...toc.matchAll(/href="#([\w-]+)"/g)].map((m) => m[1]);
    expect(hrefs).toEqual([...GROUND_NAV.map((g) => g.id), LOBBY_NAV.id]);
    for (const id of [...GROUND_NAV.map((g) => g.id), LOBBY_NAV.id]) expect(html, id).toContain(`id="${id}"`);
    expect(html).toContain('href="#basement"');
    expect(html).toMatch(/aria-label="섹션 이동"/);
  });

  it('독자를 가르는 말이 화면 어디에도 없다', () => {
    const ban = /일반 사용자|개발자용|사용자용|실무자용|개발자·실무/;
    expect(html).not.toMatch(ban);
    expect(JSON.stringify({ ROOMS, LAYERS, INCIDENT, CARDS })).not.toMatch(ban);
  });
});

describe('B2 하네스 사실 대조', () => {
  it('8겹이고 근거 파일이 실제로 있다', () => {
    expect(LAYERS).toHaveLength(8);
    for (const l of LAYERS) for (const f of l.code.split(' · ')) expect(serverFiles.some((x) => x === f || x === `harness/${f}`), f).toBe(true);
  });

  it('temperature 0.2·few-shot 9쌍·타임아웃 8초·입력 120자·enum 개수가 코드와 같다', () => {
    expect(vllm).toContain('"temperature": 0.2');
    const shots = vllm.slice(vllm.indexOf('FEW_SHOT: list'), vllm.indexOf('def build_few_shot'));
    expect(shots.match(/_user\(/g)).toHaveLength(9);
    expect(config).toMatch(/VLLM_TIMEOUT_SECONDS: float = 8\b/);
    expect(config).toMatch(/VLLM_MAX_CONCURRENCY: int = 8/);
    expect(config).toMatch(/VLLM_MAX_QUEUE: int = 16/);
    expect(reports).toMatch(/text: .*max_length=120/);
    const s = JSON.parse(schemaRaw).properties;
    expect([s.weather_mood.enum.length, s.forecast_gap.enum.length, s.gear_props.items.enum.length, s.region_code.enum.length]).toEqual([9, 5, 7, 37]);
    expect(vllm).toContain('load_model_schema()'); // 모델용 스키마는 지역 필드가 없다(ADR-188)
    const layerText = LAYERS.map((l) => l.more).join(' ');
    expect(layerText).toContain('분위기 9종·예보 차이 5종·소품 7종');
    expect(layerText).toContain('지역(37곳)은 모델에게 묻지 않고 서버가 정해요');
    expect(layerText).toContain('모범 답안 9쌍');
  });
});

describe('B3 테스트·CI 사실 대조', () => {
  it('프로브 29건이 샘플 파일·실험 기록과 같다', () => {
    expect(JSON.parse(probe)).toHaveLength(TESTS.probe);
    expect(experiments).toContain(`${TESTS.probe}건`);
  });

  it('테스트 개수와 CI 단계가 진행 기록·워크플로와 같다', () => {
    expect(progress).toContain(`pytest ${TESTS.pytest}`);
    expect(progress).toContain(`vitest ${TESTS.vitest}`);
    expect(TESTS.vitest).toBeGreaterThan(884);
    expect(ci).toMatch(/uv run ruff check/);
    expect(ci).toMatch(/uv run pytest/);
    expect(ci).toMatch(/npm run typecheck/);
    expect(ci).toMatch(/npm test/);
    expect(ci).toMatch(/branches: \[main\]/);
    expect(ci).toMatch(/pull_request/);
    expect(CI.steps).toEqual(['ruff', 'pytest', 'tsc', 'vitest']);
    // 2026-12-16 첫 실행 실패(Pillow 없음·5초 초과) → ec36ce4로 고친 뒤 통과(사용자 확인). 실행 결과를 바꾸면 이 문장도 고친다.
    expect(CI.note).toMatch(/첫 실행에서는 클라이언트 job이 깨졌어요/);
    expect(CI.note).toMatch(/두 job 모두 통과해요/);
    expect(ci).toMatch(/pillow==11\.3\.0/);
  });
});

describe('B6~B8 사실 대조', () => {
  it('장애 회고의 시각·원인·재발 방지가 ADR-177과 같다', () => {
    const adr = decisions.slice(decisions.indexOf('## ADR-177'), decisions.indexOf('## ADR-178'));
    expect(adr).toContain('10:57');
    expect(adr).toContain('종료 코드 0');
    expect(adr).toContain('Restart=on-failure');
    expect(adr).toContain('Restart=always');
    expect(adr).toContain('드라이버');
    expect(adr).toContain('추정');
    const all = INCIDENT.map((b) => b.when + b.title + b.text).join(' ');
    expect(all).toContain('10:57');
    expect(all).toContain('Restart=always');
    expect(all).toContain('추정');
    expect(all).not.toMatch(/집의|집 PC|집에서|우리 집|집 컴퓨터/);
  });

  it('k8s는 쓰지 않았다고 ADR-180과 같게 적는다', () => {
    expect(decisions).toMatch(/k8s는 도입하지 않고/);
    expect(html).toContain('id="k8s-title"');
  });

  it('결정 카드 4장의 근거 ADR이 실제로 있고 숫자가 원문과 같다', () => {
    expect(CARDS).toHaveLength(4);
    for (const c of CARDS) for (const n of c.adr.match(/ADR-\d+/g) ?? []) expect(decisions, n).toContain(`## ${n}`);
    expect(experiments).toContain('37.9%');
    expect(experiments).toContain('12/24 (50%)');
    expect(manager).toMatch(/CHAT_LOG_MAX = 100/);
    expect(manager).toMatch(/CHAT_LOG_TTL_S = 30 \* 60/);
    for (const c of CARDS) {
      expect(c.options.length).toBeGreaterThan(10);
      expect(c.chosen.length).toBeGreaterThan(10);
      expect(c.why.length).toBeGreaterThan(10);
    }
  });

  it('대용량 트래픽을 받아 봤다고 쓰지 않는다', () => {
    expect(html).toContain('대용량 트래픽을 실제로 받아 본 서비스는 아니에요');
    expect(html + JSON.stringify({ ROOMS, LAYERS, CARDS })).not.toMatch(/대용량 트래픽을 (처리|받았)/);
  });
});

// 구조 소개 페이지(/about, ADR-039)의 도해·시나리오 데이터.
// 내용은 코드·docs(02-architecture, 03-progress, 04-decisions)의 사실만 쓴다.
// 공개 페이지이므로 IP·내부 주소·포트·호스트명·비밀값·계정 정보는 넣지 않는다(data.test.ts가 검사).

export type Palette = 'blue' | 'orange' | 'pink' | 'red' | 'teal' | 'violet' | 'yellow' | 'gray';

export interface Zone {
  id: string;
  label: string;
  /** 격자 좌표(왼쪽 위 모서리)와 크기 */
  x: number;
  y: number;
  w: number;
  d: number;
  palette: Palette;
}

export interface Block {
  id: string;
  zone: string;
  label: string;
  x: number;
  y: number;
  w: number;
  d: number;
  /** 높이(px) */
  h: number;
  palette: Palette;
}

export interface Link {
  id: string;
  from: string;
  to: string;
  /** 중간 경유점(격자 좌표). 없으면 두 블록 중심을 직선으로 잇는다 */
  via?: Array<[number, number]>;
}

export interface StepLink {
  id: string;
  /** true면 to → from 방향으로 데이터 점이 흐른다 */
  rev?: boolean;
}

export interface Step {
  text: string;
  blocks: string[];
  links: StepLink[];
  /** 경고색(붉은 빛)으로 강조할 블록 */
  warn?: string[];
  card: { title: string; lines: string[] };
}

export interface Scenario {
  id: string;
  title: string;
  steps: Step[];
}

export const ZONES: Zone[] = [
  { id: 'device', label: '내 기기', x: 0, y: 8, w: 6, d: 6, palette: 'blue' },
  { id: 'cloudflare', label: 'CLOUDFLARE', x: 8, y: 0, w: 8, d: 5, palette: 'orange' },
  { id: 'mac', label: 'MAC MINI · M4', x: 8, y: 8, w: 8, d: 8, palette: 'pink' },
  { id: 'windows', label: 'WINDOWS 11 · WSL2 · RTX 4060 TI 8GB', x: 18, y: 8, w: 6, d: 8, palette: 'yellow' },
  { id: 'monitor', label: '모니터링', x: 18, y: 0, w: 6, d: 5, palette: 'gray' },
];

export const BLOCKS: Block[] = [
  { id: 'browser', zone: 'device', label: '브라우저', x: 2, y: 10, w: 2, d: 2, h: 22, palette: 'blue' },
  { id: 'edge', zone: 'cloudflare', label: '엣지', x: 9, y: 1.5, w: 2, d: 2, h: 20, palette: 'orange' },
  { id: 'tunnel', zone: 'cloudflare', label: '터널', x: 13, y: 1.5, w: 2, d: 2, h: 16, palette: 'orange' },
  { id: 'sqlite', zone: 'mac', label: 'SQLite', x: 9, y: 9, w: 2, d: 2, h: 14, palette: 'teal' },
  { id: 'cloudflared', zone: 'mac', label: 'cloudflared', x: 13, y: 9, w: 2, d: 2, h: 16, palette: 'orange' },
  { id: 'redis', zone: 'mac', label: 'Redis', x: 9, y: 13, w: 2, d: 2, h: 18, palette: 'red' },
  { id: 'app', zone: 'mac', label: 'FastAPI', x: 12.75, y: 12.75, w: 2.5, d: 2.5, h: 30, palette: 'pink' },
  { id: 'vllm', zone: 'windows', label: 'vLLM', x: 18.75, y: 8.75, w: 2.5, d: 2.5, h: 30, palette: 'yellow' },
  { id: 'tailscale', zone: 'windows', label: 'Tailscale', x: 19, y: 13, w: 2, d: 2, h: 16, palette: 'violet' },
  { id: 'uptime', zone: 'monitor', label: 'UptimeRobot', x: 19, y: 1, w: 2, d: 2, h: 14, palette: 'gray' },
  { id: 'cfalert', zone: 'monitor', label: '터널 알림', x: 21.2, y: 2.6, w: 2, d: 1.8, h: 12, palette: 'gray' },
];

export const LINKS: Link[] = [
  { id: 'browser-edge', from: 'browser', to: 'edge', via: [[3, 2.5]] },
  { id: 'edge-tunnel', from: 'edge', to: 'tunnel' },
  { id: 'tunnel-cloudflared', from: 'tunnel', to: 'cloudflared' },
  { id: 'cloudflared-app', from: 'cloudflared', to: 'app' },
  { id: 'app-redis', from: 'app', to: 'redis' },
  { id: 'app-sqlite', from: 'app', to: 'sqlite' },
  { id: 'app-tailscale', from: 'app', to: 'tailscale' },
  { id: 'tailscale-vllm', from: 'tailscale', to: 'vllm' },
  { id: 'uptime-edge', from: 'uptime', to: 'edge', via: [[20, -0.5], [10, -0.5]] },
  { id: 'cfalert-tunnel', from: 'cfalert', to: 'tunnel', via: [[22.2, 4.2], [14, 4.2]] },
];

const ENTRY: StepLink[] = [
  { id: 'browser-edge' },
  { id: 'edge-tunnel' },
  { id: 'tunnel-cloudflared' },
  { id: 'cloudflared-app' },
];
const ENTRY_REV: StepLink[] = ENTRY.map((l) => ({ ...l, rev: true }));

export const SCENARIOS: Scenario[] = [
  {
    id: 'report',
    title: '제보 처리',
    steps: [
      {
        text: '브라우저가 제보(닉네임·본문 120자·위치 힌트)를 POST /api/reports로 보내요. 탭마다 만든 임의 세션 ID가 헤더에 실려요.',
        blocks: ['browser'],
        links: [{ id: 'browser-edge' }],
        card: {
          title: '브라우저 · Phaser 3 광장',
          lines: ['광장은 Phaser 3 캔버스, 입력·현황판은 바닐라 DOM', '앱 코드 11KB + Phaser 316KB (gzip)', '로그인·쿠키 없이 닉네임만 입력'],
        },
      },
      {
        text: 'Cloudflare 엣지가 HTTPS를 풀고, 제보 경로에는 요청 제한 규칙을 적용해요. IP 판단은 여기서만 해요.',
        blocks: ['edge'],
        links: [{ id: 'browser-edge' }],
        card: {
          title: 'Cloudflare 엣지',
          lines: ['제보 POST는 10초에 2회 초과 시 10초 차단 (ADR-027)', '해시 붙은 번들은 1년 캐시, index.html은 no-cache', '공유기 포트포워딩 없이 공개'],
        },
      },
      {
        text: '요청은 Cloudflare 터널을 타고 Mac mini의 cloudflared로 들어와 앱 서버에 전달돼요.',
        blocks: ['tunnel', 'cloudflared'],
        links: [{ id: 'edge-tunnel' }, { id: 'tunnel-cloudflared' }, { id: 'cloudflared-app' }],
        card: {
          title: 'Cloudflare Tunnel',
          lines: ['Mac에서 바깥으로 연결하는 방식이라 인바운드 포트가 없어요', 'cloudflared는 launchd 서비스로 상시 실행 (ADR-024)', '서울 엣지 연결 4개 확인'],
        },
      },
      {
        text: 'FastAPI가 닉네임·금칙어를 검사하고, Redis로 세션당 5분 1회 쿨다운을 확인해요. 걸리면 GPU를 부르지 않고 429를 돌려줘요.',
        blocks: ['app', 'redis'],
        links: [{ id: 'app-redis' }],
        card: {
          title: 'FastAPI · Redis 쿨다운',
          lines: ['금칙어·형식 오류(422)는 쿨다운을 소모하지 않아요', 'SET NX EX 300 — 5분에 1회 (ADR-019)', '남은 시간은 클라이언트에 카운트다운으로 표시'],
        },
      },
      {
        text: '본문의 전화번호·상세 주소를 마스킹하고 120자로 정리해요. 동시에 8건까지만 모델에 보내고, 대기 16건을 넘으면 기다리지 않고 폴백으로 처리해요.',
        blocks: ['app'],
        links: [],
        card: {
          title: 'FastAPI · 전처리와 동시 상한',
          lines: ['마스킹을 먼저 하고 자르기 — 번호 일부가 남지 않게', 'LimitedProvider: 동시 8 / 대기 16 (ADR-036)', '동시 24건까지 실측 폴백 0건'],
        },
      },
      {
        text: 'Tailscale 사설망을 건너 vLLM에 JSON Schema를 지정한 Structured Outputs 요청을 보내요. 모델은 스키마에 맞는 JSON만 만들어요.',
        blocks: ['tailscale', 'vllm'],
        links: [{ id: 'app-tailscale' }, { id: 'tailscale-vllm' }],
        card: {
          title: 'vLLM · Qwen3-4B-Instruct-2507 FP8',
          lines: ['response_format json_schema, temperature 0.2, 최대 400토큰', '지연 p50 2.0초 / p95 2.2초 (26개 샘플)', '동시 8건도 p50 2.6초 — 한 배치로 처리'],
        },
      },
      {
        text: '후처리로 지역·길이·중복을 보정하고 스키마를 다시 검증해요. 실패·타임아웃(8초)이면 안전한 기본 카드(UNCLEAR)로 폴백해요.',
        blocks: ['app'],
        links: [{ id: 'app-tailscale', rev: true }],
        card: {
          title: 'FastAPI · 검증과 폴백',
          lines: ['지역은 강남구로 강제, 키워드 중복 제거, NONE 정리', '검증 실패·오류·타임아웃은 UNCLEAR 폴백 카드', '폴백은 집계·현황판에서 제외'],
        },
      },
      {
        text: '제보 원문(마스킹본)과 결과를 SQLite에 저장하고, 폴백이 아니면 Redis에 소품·키워드·분위기를 60분 윈도우로 집계해요.',
        blocks: ['sqlite', 'redis'],
        links: [{ id: 'app-sqlite' }, { id: 'app-redis' }],
        card: {
          title: 'SQLite · Redis',
          lines: ['SQLite: 제보 7일 보관 후 자동 삭제 (ADR-026)', 'Redis: 소품 sorted set(점수=시각, 멤버=세션), TTL 3900초', '같은 소품을 서로 다른 2명이 60분 안에 제보하면 활성'],
        },
      },
      {
        text: 'WebSocket으로 광장의 모든 접속자에게 새 제보와 현황판이 전달돼요. 소품이 켜지면 광장의 거치대에 나타나요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '광장 갱신',
          lines: ['report_added 한 번으로 말풍선·현황판·소품 동시 갱신', '현황판: 키워드, 대표 분위기, 최신 제보 10건', '새로고침 없이 모든 탭에 반영'],
        },
      },
    ],
  },
  {
    id: 'plaza',
    title: '광장 실시간',
    steps: [
      {
        text: '광장에 들어오면 브라우저가 WebSocket으로 방에 접속해 입장(join) 메시지를 보내요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: 'WebSocket 방 서버',
          lines: ['REST와 같은 터널·같은 FastAPI 프로세스', '방은 강남구 1개 (ADR-003)', '같은 탭 새로고침은 자동 재입장 (ADR-022)'],
        },
      },
      {
        text: '서버가 정원을 확인해요. 20명까지는 플레이어, 넘으면 관람 모드(제보는 가능, 이동·채팅은 불가)로 들어와요.',
        blocks: ['app'],
        links: [],
        card: {
          title: 'FastAPI · 정원',
          lines: ['정원 20명, 관람자 최대 100명 (ADR-007·008)', '빈자리가 생기면 입장하기 버튼이 켜져요', '자동 입장은 하지 않아요'],
        },
      },
      {
        text: '표시 이름에는 서버가 세션별 태그를 붙여요. 같은 닉네임이 여럿이어도 구분되고, 태그로 세션을 거슬러 찾을 수 없어요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '닉네임 태그 (ADR-029)',
          lines: ['HMAC-SHA256(서버 비밀값, 세션 ID)의 앞 4자리 16진수', '예: 비오는날#3f2a — 직접 고를 수 없어요', '태그 값으로 캐릭터 색 8가지 중 하나를 자동 배정'],
        },
      },
      {
        text: '이동은 타일 단위로 보내요. 서버가 맵 충돌·인접 여부·속도를 검증한 뒤 모두에게 브로드캐스트하고, 각 화면이 타일 사이를 보간해요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '이동 검증 (ADR-016)',
          lines: ['클라이언트 120ms/타일 전송, 서버는 최소 100ms 간격', '25명 부하 시험: 왕복 p50 3.7ms / p95 9.9ms (로컬)', '서버 CPU 평균 11.8% — 코어 1개 기준'],
        },
      },
      {
        text: '채팅은 말풍선으로 바로 퍼져요. 금칙어와 길이(40자)·간격(1초)만 검사하고, GPU는 쓰지 않아요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '채팅 (ADR-018)',
          lines: ['vLLM을 부르지 않고 집계에도 넣지 않아요', '왕복 p50 4.6ms / p95 10.6ms (로컬)', '제보와 입력창을 분리해 잡담이 날씨 집계에 섞이지 않아요'],
        },
      },
    ],
  },
  {
    id: 'failure',
    title: '장애 대응',
    steps: [
      {
        text: 'vLLM이 내려가면 앱은 /api/health에서 모델 서버 상태를 확인해 degraded로 알려요. 사이트 자체는 계속 200으로 응답해요.',
        blocks: ['app', 'tailscale'],
        warn: ['vllm'],
        links: [{ id: 'app-tailscale' }, { id: 'tailscale-vllm' }],
        card: {
          title: '헬스체크',
          lines: ['모델 서버 확인 2초 제한, 결과 30초 캐시', '응답: status ok/degraded, llm ok/down/mock', '주소·모델명은 응답에 싣지 않아요'],
        },
      },
      {
        text: '이때 들어온 제보는 타임아웃(8초)이나 연결 오류로 폴백 카드가 돼요. 이동·채팅·현황판은 그대로 동작해요.',
        blocks: ['app'],
        warn: ['vllm'],
        links: [],
        card: {
          title: '폴백 카드',
          lines: ['UNCLEAR·"제보를 정리하지 못했어요"', 'SQLite에만 저장, 집계·브로드캐스트 제외', '대기열 초과(16건)도 같은 폴백'],
        },
      },
      {
        text: '개발·원격 환경에서는 같은 스키마를 내는 Mock 제공자로 바꿔 쓸 수 있어요. 설정으로 고르는 것이고 운영 중 자동 전환은 아니에요.',
        blocks: ['app'],
        links: [],
        card: {
          title: 'LLMHarnessProvider',
          lines: ['vLLM 호출부는 추상 인터페이스 뒤에 있어요', 'MockLLMProvider가 같은 JSON 스키마를 반환', '원격에서도 개발·테스트가 가능'],
        },
      },
      {
        text: '앱 프로세스가 죽으면 launchd KeepAlive가 10초 간격으로 다시 띄워요. Redis도 같은 방식으로 관리해요.',
        blocks: ['app', 'redis'],
        links: [],
        card: {
          title: 'launchd 상시 실행 (ADR-028)',
          lines: ['로그인·재부팅 시 자동 기동, 비정상 종료 시 재시작', '프로세스를 강제 종료해 재기동 확인', 'Windows 쪽 vLLM은 WSL2 systemd 서비스'],
        },
      },
      {
        text: '바깥에서도 지켜봐요. UptimeRobot이 /api/health를 확인하고, Cloudflare가 터널 연결이 끊기면 알려 줘요.',
        blocks: ['uptime', 'cfalert', 'edge', 'tunnel'],
        links: [{ id: 'uptime-edge' }, { id: 'cfalert-tunnel' }],
        card: {
          title: '외부 감시 (ADR-033)',
          lines: ['UptimeRobot 기본 HTTP 감시(무료 요금제)', 'Cloudflare 터널 상태 알림(이메일)', '한계: health는 항상 200이라 모델 서버 다운은 이 감시로 못 잡아요'],
        },
      },
    ],
  },
  {
    id: 'privacy',
    title: '개인정보',
    steps: [
      {
        text: '앱 서버는 방문자 IP를 저장하거나 기록하지 않고, IP 관련 헤더도 읽지 않아요. IP로 하는 판단(요청 제한)은 Cloudflare에서만 해요.',
        blocks: ['edge', 'app'],
        links: [{ id: 'tunnel-cloudflared' }, { id: 'cloudflared-app' }],
        card: {
          title: 'IP 미저장 (ADR-025·027)',
          lines: ['앱 접근 로그에는 내부 주소만 남아요', 'Cloudflare는 구조상 방문자 IP를 볼 수 있어요', '쿠키·로그인 없음'],
        },
      },
      {
        text: '세션 ID는 탭마다 브라우저가 만든 임의 UUID이고, 화면의 이름표 태그는 그 값을 서버 비밀값으로 해시한 것이라 거꾸로 찾을 수 없어요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '익명 세션',
          lines: ['닉네임 + 자동 태그만 보여요', '태그 4자리(65,536가지)라 드물게 겹칠 수 있어요', '새 탭은 새 세션으로 시작해요'],
        },
      },
      {
        text: '제보 본문과 위치 힌트의 전화번호·상세 주소는 저장 전에 마스킹돼요.',
        blocks: ['app'],
        links: [],
        card: {
          title: '개인정보 마스킹',
          lines: ['모델에 보내기 전에 먼저 마스킹', '"영하로 5도" 같은 날씨 표현은 지우지 않게 회귀 테스트', '닉네임·본문·위치에 금칙어 필터'],
        },
      },
      {
        text: '제보 기록은 7일이 지나면 자동 삭제되고, Redis 집계는 약 65분 뒤 사라져요.',
        blocks: ['sqlite', 'redis'],
        links: [{ id: 'app-sqlite' }, { id: 'app-redis' }],
        card: {
          title: '자동 삭제 (ADR-026)',
          lines: ['기동 시 1회 + 1시간마다 정리', '경계값(정확히 7일 유지, +1초 삭제) 테스트', 'Redis 키 TTL 3900초'],
        },
      },
    ],
  },
];

export const TECH: Array<{ area: string; stack: string }> = [
  { area: '클라이언트', stack: 'Phaser 3 · Vite · TypeScript · 바닐라 DOM UI' },
  { area: '앱 서버', stack: 'Python 3.12 · FastAPI(REST·WebSocket) · uv' },
  { area: '저장', stack: 'SQLite(제보 7일) · Redis(집계·쿨다운, 메모리 상한 64MB)' },
  { area: '추론', stack: 'vLLM · Qwen3-4B-Instruct-2507 FP8 · Structured Outputs' },
  { area: '네트워크', stack: 'Cloudflare Tunnel(공개) · Tailscale(서버 간 사설망)' },
  { area: '운영', stack: 'launchd(Mac) · systemd(WSL2) · UptimeRobot' },
  { area: '화풍', stack: 'Kenney Tiny Town(CC0) · 자체 제작 도트 · 갈무리 Galmuri11' },
];

export const DECISIONS: Array<{ adr: string; title: string; why: string }> = [
  { adr: 'ADR-001', title: '추론과 앱 서버를 두 기기로 분리', why: 'Mac mini는 업무 머신이라 가볍게, 추론은 CUDA가 있는 Windows(WSL2)에서' },
  { adr: 'ADR-002', title: '이미지를 실시간 생성하지 않는다', why: '8GB VRAM에서 지연을 짧게 — 신호를 사전 제작 도트에 매핑' },
  { adr: 'ADR-004', title: '서버 간은 Tailscale, 공개는 Cloudflare Tunnel', why: '추론 포트를 외부에 열지 않고 포트포워딩도 없이' },
  { adr: 'ADR-018', title: '채팅과 제보를 분리', why: 'GPU 호출을 제보로 한정하고 잡담이 집계에 섞이지 않게' },
  { adr: 'ADR-025', title: '전체 공개 + 익명성', why: '로그인 없이 닉네임만으로, IP는 앱에 남기지 않기' },
  { adr: 'ADR-027', title: '남용은 Cloudflare 요청 제한으로', why: '앱이 IP를 몰라도 도배를 막는 가장 가벼운 방법' },
  { adr: 'ADR-036', title: 'vLLM 동시 호출 8건 + 대기 16건', why: '8건을 넘으면 어차피 줄을 서니 서버에서 세우고, 넘치면 즉시 폴백' },
];

// 구조 소개 페이지(/about, ADR-039, T27·T76에서 현재 구현 기준으로 갱신)의 도해·시나리오 데이터.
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
  { id: 'mac', label: 'MAC MINI · M4', x: 8, y: 8, w: 8, d: 13, palette: 'pink' },
  { id: 'kmazone', label: '기상청 · 공공데이터포털', x: 8, y: 22, w: 8, d: 4, palette: 'teal' },
  { id: 'windows', label: 'WINDOWS 11 · WSL2 · RTX 4060 TI 8GB', x: 18, y: 8, w: 6, d: 8, palette: 'yellow' },
  { id: 'monitor', label: '모니터링', x: 18, y: 0, w: 6, d: 5, palette: 'gray' },
];

export const BLOCKS: Block[] = [
  { id: 'browser', zone: 'device', label: '브라우저', x: 0.5, y: 9.5, w: 2, d: 2, h: 22, palette: 'blue' },
  { id: 'fx', zone: 'device', label: '전광판·날씨', x: 3.5, y: 11.5, w: 2, d: 2, h: 14, palette: 'blue' },
  { id: 'edge', zone: 'cloudflare', label: '엣지', x: 9, y: 1.5, w: 2, d: 2, h: 20, palette: 'orange' },
  { id: 'tunnel', zone: 'cloudflare', label: '터널', x: 13, y: 1.5, w: 2, d: 2, h: 16, palette: 'orange' },
  { id: 'sqlite', zone: 'mac', label: 'SQLite', x: 9, y: 9, w: 2, d: 2, h: 14, palette: 'teal' },
  { id: 'cloudflared', zone: 'mac', label: 'cloudflared', x: 13, y: 9, w: 2, d: 2, h: 16, palette: 'orange' },
  { id: 'redis', zone: 'mac', label: 'Redis', x: 9, y: 13, w: 2, d: 2, h: 18, palette: 'red' },
  { id: 'app', zone: 'mac', label: 'FastAPI', x: 12.75, y: 12.75, w: 2.5, d: 2.5, h: 30, palette: 'pink' },
  { id: 'collector', zone: 'mac', label: '수집기', x: 9, y: 16, w: 2, d: 1.8, h: 12, palette: 'teal' },
  { id: 'chatmem', zone: 'mac', label: '채팅 메모리', x: 13, y: 16, w: 2, d: 1.8, h: 10, palette: 'violet' },
  { id: 'worker', zone: 'mac', label: '워커', x: 13, y: 18.8, w: 2, d: 1.8, h: 16, palette: 'yellow' },
  { id: 'kma', zone: 'kmazone', label: '기상청 API', x: 12.5, y: 22.8, w: 2.2, d: 2, h: 16, palette: 'teal' },
  { id: 'vllm', zone: 'windows', label: 'vLLM', x: 18.75, y: 8.75, w: 2.5, d: 2.5, h: 30, palette: 'yellow' },
  { id: 'tailscale', zone: 'windows', label: 'Tailscale', x: 19, y: 13, w: 2, d: 2, h: 16, palette: 'violet' },
  { id: 'uptime', zone: 'monitor', label: 'UptimeRobot', x: 19, y: 1, w: 2, d: 2, h: 14, palette: 'gray' },
  { id: 'cfalert', zone: 'monitor', label: '터널 알림', x: 21.2, y: 2.6, w: 2, d: 1.8, h: 12, palette: 'gray' },
];

export const LINKS: Link[] = [
  { id: 'browser-edge', from: 'browser', to: 'edge', via: [[1.5, 2.5]] },
  { id: 'browser-fx', from: 'browser', to: 'fx' },
  { id: 'edge-tunnel', from: 'edge', to: 'tunnel' },
  { id: 'tunnel-cloudflared', from: 'tunnel', to: 'cloudflared' },
  { id: 'cloudflared-app', from: 'cloudflared', to: 'app' },
  { id: 'app-redis', from: 'app', to: 'redis' },
  { id: 'app-sqlite', from: 'app', to: 'sqlite' },
  { id: 'app-chatmem', from: 'app', to: 'chatmem' },
  { id: 'kma-collector', from: 'kma', to: 'collector' },
  { id: 'collector-redis', from: 'collector', to: 'redis' },
  { id: 'app-tailscale', from: 'app', to: 'tailscale' },
  { id: 'tailscale-vllm', from: 'tailscale', to: 'vllm' },
  { id: 'worker-redis', from: 'worker', to: 'redis', via: [[8.5, 19.7], [8.5, 14]] },
  { id: 'worker-tailscale', from: 'worker', to: 'tailscale', via: [[17.5, 19.7], [17.5, 14]] },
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
          title: '브라우저 · Phaser 3 맵',
          lines: ['맵은 Phaser 3 캔버스, 입력·현황판은 바닐라 DOM', '제보는 채팅과 따로 입력해요 — 잡담이 집계에 섞이지 않게', '로그인·쿠키 없이 닉네임만 입력'],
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
          lines: ['Mac에서 바깥으로 연결하는 방식이라 인바운드 포트가 없어요', 'cloudflared는 launchd 서비스로 상시 실행 (ADR-024)'],
        },
      },
      {
        text: 'FastAPI가 닉네임·금칙어를 검사하고, Redis로 세션당 5분 1회 쿨다운을 확인해요. 걸리면 GPU를 부르지 않고 429를 돌려줘요. 통과하면 본문의 전화번호·상세 주소를 웹에서 먼저 마스킹해요.',
        blocks: ['app', 'redis'],
        links: [{ id: 'app-redis' }],
        card: {
          title: 'FastAPI · 검사와 마스킹',
          lines: ['금칙어·형식 오류(422)는 쿨다운을 소모하지 않아요', 'SET NX EX 300 — 5분에 1회 (ADR-019)', '마스킹을 먼저 하고 자르기 — 원문은 Redis에 넣지 않아요'],
        },
      },
      {
        text: '웹 서버는 마스킹한 제보를 Redis Stream(우편함)에 넣고 곧바로 202 접수와 작업 번호·대기 순번을 돌려줘요. 제보자 화면은 모델을 기다리지 않고 "접수 완료 · 정리 중"으로 바뀌어요.',
        blocks: ['app', 'redis', 'browser'],
        links: [{ id: 'app-redis' }, ...ENTRY_REV],
        card: {
          title: '접수 즉시 응답 (ADR-174)',
          lines: ['Redis Stream의 소비자 그룹(harness)에 작업을 쌓아요', '응답은 202 {job_id, position} — 모델 호출은 아직 시작 전', '처리 중·대기 작업이 24건 이상이면 큐에 넣지 않고 웹이 바로 규칙 정리기로 처리'],
        },
      },
      {
        text: '별도 워커 프로세스가 Stream에서 작업을 꺼내요. 모델에 보내기 직전, Redis에 캐시된 최신 기상청 실황 한 줄(기온·체감·하늘·풍속)을 참고 정보로 붙여요. 오래됐거나 없으면 붙이지 않아요.',
        blocks: ['worker', 'redis'],
        links: [{ id: 'worker-redis' }],
        card: {
          title: '워커 · 하네스 참고 정보 (ADR-050)',
          lines: ['워커는 launchd로 상시 실행되는 별도 프로세스(XREADGROUP)', '요청 JSON의 kma_now 필드 — 제보에 없는 내용은 가져오지 않게 지시', '지연(stale)이거나 데이터가 없으면 생략'],
        },
      },
      {
        text: '워커가 Tailscale 사설망을 건너 vLLM에 JSON Schema를 지정한 Structured Outputs 요청을 보내요. 모델은 스키마에 맞는 JSON만 만들어요. 동시 8건까지만 보내고 8초를 넘기면 포기해요.',
        blocks: ['worker', 'tailscale', 'vllm'],
        links: [{ id: 'worker-tailscale' }, { id: 'tailscale-vllm' }],
        card: {
          title: 'vLLM · Qwen3-4B-Instruct-2507 FP8',
          lines: ['response_format json_schema, temperature 0.2, 최대 400토큰', '지연 p50 2.0초 / p95 2.2초 (26개 샘플)', '동시 8건도 p50 2.6초 — 한 배치로 처리, LimitedProvider 동시 8 / 대기 16 (ADR-036)'],
        },
      },
      {
        text: '후처리로 지역·길이·중복을 보정하고 스키마를 다시 검증해요. 모델이 실패하거나 8초를 넘기면 규칙 정리기가 한 번 더 정리하고, 그것도 안 되면 안전한 기본 카드(UNCLEAR)로 폴백해요.',
        blocks: ['worker'],
        links: [{ id: 'worker-tailscale', rev: true }],
        card: {
          title: '워커 · 검증과 폴백',
          lines: ['지역은 고른 장소의 구·시로 강제(37개 중 하나), 키워드 중복 제거, NONE 정리', '모델 오류·타임아웃은 규칙 정리기 예비(ADR-096), 규칙도 못 잡으면 UNCLEAR 카드', '스키마 검증 실패와 UNCLEAR 폴백은 집계·현황판에서 제외'],
        },
      },
      {
        text: '워커가 제보와 결과를 SQLite에 저장하고, 폴백이 아니면 Redis에 소품·키워드·분위기·체감 차이를 지역(구·시)별 60분 윈도우로 집계해요. 저장·집계·보상까지 워커가 끝내서 정확히 한 번만 처리돼요.',
        blocks: ['worker', 'sqlite', 'redis'],
        links: [{ id: 'worker-redis' }],
        card: {
          title: '워커 · SQLite · Redis',
          lines: ['SQLite: 제보 7일 보관 후 자동 삭제 (ADR-026)', 'Redis: 소품 sorted set(점수=시각, 멤버=세션), TTL 3900초', '처리가 끝난 작업은 Stream에서 지워요(XACK·XDEL). 워커가 죽었다 살아나면 남은 작업을 다시 가져가요'],
        },
      },
      {
        text: '워커가 결과를 Redis에 10분 동안 두고 Pub/Sub(방송)으로 "끝났어요"를 알려요. 웹 서버가 이 방송을 받아요.',
        blocks: ['worker', 'redis', 'app'],
        links: [{ id: 'worker-redis' }, { id: 'app-redis', rev: true }],
        card: {
          title: 'Redis Pub/Sub 방송 (ADR-174)',
          lines: ['결과는 작업 번호 키에 10분만 두고, 알림은 Pub/Sub 채널로 보내요', '방송을 놓쳤을 때를 위해 본인 세션만 쓰는 조회 주소도 있어요', '워커가 없거나 Redis 오류면 웹이 예전처럼 직접 처리해요'],
        },
      },
      {
        text: 'WebSocket으로 제보자에게 결과(report_result)가 가고, 같은 지역 방들의 접속자에게는 새 제보(report_added)와 현황판이 전달돼요. 말풍선·현황판이 바뀌고, 다수의 분위기가 비·눈·바람이면 날씨 연출도 바뀌어요.',
        blocks: ['app', 'browser', 'fx'],
        links: [...ENTRY_REV, { id: 'browser-fx' }],
        card: {
          title: '화면 갱신',
          lines: ['제보 창은 같은 자리에서 결과 카드로 바뀌어요(닫았다면 알림으로 도착)', '소품은 맵 바닥이 아니라 현황판 "챙기면 좋은 것"에 보여요', '새로고침 없이 모든 탭에 반영'],
        },
      },
    ],
  },
  {
    id: 'plaza',
    title: '실시간 접속',
    steps: [
      {
        text: '장소를 고르고 닉네임·캐릭터(남·여)를 정하면, 브라우저가 WebSocket으로 그 장소의 방에 접속해 입장(join) 메시지를 보내요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: 'WebSocket 방 서버',
          lines: ['REST와 같은 터널·같은 FastAPI 프로세스', '장소 하나 = 방 하나(ADR-085·091), 맵은 한 화면(30x20칸, ADR-045)', '같은 탭 새로고침은 자동 재입장 (ADR-022)'],
        },
      },
      {
        text: '서버가 정원을 확인해요. 20명까지는 플레이어, 넘으면 관람 모드(제보·읽기는 가능, 이동·채팅은 불가)로 들어와요.',
        blocks: ['app'],
        links: [],
        card: {
          title: 'FastAPI · 정원',
          lines: ['장소마다 정원 20명, 관람자 최대 100명 (ADR-007·008)', '빈자리가 생기면 입장하기 버튼이 켜져요', '자동 입장은 하지 않아요'],
        },
      },
      {
        text: '표시 이름에는 서버가 세션별 태그를 붙여요. 같은 닉네임이 여럿이어도 구분되고, 태그로 세션을 거슬러 찾을 수 없어요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '닉네임 태그 (ADR-029)',
          lines: ['HMAC-SHA256(서버 비밀값, 세션 ID)의 앞 4자리 16진수', '예: 비오는날#3f2a — 직접 고를 수 없어요', '머리색 8가지는 태그로 자동 배정'],
        },
      },
      {
        text: '입장 뒤에도 꾸미기로 성별·머리색과 상의·하의·모자·가방을 바꿀 수 있어요. 서버가 값을 검증해 방 전체에 알리고, 모두의 화면에서 스프라이트가 바뀌어요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '외형 바꾸기 (ADR-047·073)',
          lines: ['appearance 메시지 — 1초에 1회, 잘못된 값은 무시', '겨울 한정 옷은 12/1~1/15(한국 시각)에만 입을 수 있어요', '고른 값은 이 브라우저에만 기억(localStorage)'],
        },
      },
      {
        text: '이동은 타일 단위로 보내요. 서버가 맵 충돌·인접 여부·평균 속도를 검증한 뒤 모두에게 브로드캐스트하고, 각 화면이 타일 사이를 보간해요. 벤치 앞에서 벤치 쪽으로 계속 걸으면 앉아요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '이동 검증 · 앉기 (ADR-016·048·135)',
          lines: ['클라이언트 120ms/타일 전송, 서버는 평균 속도로 검사해 순간적인 몰림은 허용(ADR-135)', '거부된 이동은 번호(epoch)로 구분해 뒤늦은 거부 응답을 무시(ADR-136)', '앉기는 서버가 벤치 칸과 빈자리를 검증, 한 칸에 1명'],
        },
      },
      {
        text: '채팅은 말풍선으로 바로 퍼져요. 금칙어와 길이(40자)·간격(1초)만 검사하고, GPU는 쓰지 않아요. 통과한 최근 100개는 서버 메모리에만 잠깐 기억해요.',
        blocks: ['app', 'chatmem', 'browser'],
        links: [{ id: 'app-chatmem' }, ...ENTRY_REV],
        card: {
          title: '채팅 (ADR-018·051)',
          lines: ['vLLM을 부르지 않고 집계에도 넣지 않아요', '링 버퍼 100개·30분, DB·Redis 저장 없음 — 서버가 재시작되면 사라져요', '왕복 p50 4.6ms / p95 10.6ms (로컬)'],
        },
      },
      {
        text: '새로 들어온 사람에게는 입장 스냅샷(welcome)에 그 최근 채팅이 함께 실려, 채팅 기록 창에서 방금까지의 대화를 이어 볼 수 있어요.',
        blocks: ['chatmem', 'app', 'browser'],
        links: [{ id: 'app-chatmem', rev: true }, ...ENTRY_REV],
        card: {
          title: '채팅 기록 창 (ADR-051)',
          lines: ['데스크톱은 왼쪽 아래 반투명 로그, 휴대폰은 접힌 3줄 + 탭하면 기록 창', '입장·새 제보 알림 줄은 클라이언트가 만들어 다른 색으로 표시', '"채팅은 저장되지 않아요" 안내 · 관람자도 읽기 가능'],
        },
      },
    ],
  },
  {
    id: 'kma',
    title: '기상청 실황',
    steps: [
      {
        text: '서버의 수집기가 사람이 있는 지역을 10분마다 기상청 단기예보 조회서비스(공공데이터포털)에서 불러와요. 브라우저는 기상청에 직접 접속하지 않고, API 키도 서버에만 있어요.',
        blocks: ['kma', 'collector'],
        links: [{ id: 'kma-collector' }],
        card: {
          title: '기상청 단기예보 API (ADR-050·090)',
          lines: ['지역(구·시)마다 격자 한 곳의 초단기실황·초단기예보·단기예보', '사람이 있는 지역만 수집하고 하루 호출 상한을 둬요(ADR-090)', '화면에는 항상 "출처: 기상청"을 표시'],
        },
      },
      {
        text: '받은 값을 정규화해요. 기온·강수·하늘·바람·습도, 오늘 최저/최고와 다음 몇 시간 예보, 그리고 기온과 풍속으로 계산한 체감온도까지 한 덩어리로 만들어요.',
        blocks: ['collector'],
        links: [],
        card: {
          title: '정규화와 체감온도',
          lines: ['체감온도는 기상청 겨울·여름 공식으로 서버에서 계산', '인증키·요청 주소는 로그·응답·오류 메시지에 남기지 않아요', '실패하면 이전 성공값을 유지하고 간격을 늘려 재시도'],
        },
      },
      {
        text: '결과는 Redis에 캐시되고(6시간), 앱 서버가 재시작돼도 바로 복구돼요. 앱은 이 캐시를 읽어 현황판 데이터에 실어요.',
        blocks: ['collector', 'redis', 'app'],
        links: [{ id: 'collector-redis' }, { id: 'app-redis', rev: true }],
        card: {
          title: 'Redis 캐시',
          lines: ['마지막 성공값 TTL 6시간', '90분 넘게 갱신이 없으면 "업데이트 지연 중"으로 표시', '실황이 바뀌면 보드 갱신을 밀어 줘요'],
        },
      },
      {
        text: '현황판에 기상청 실황 카드와 "체감 차이" 카드가 나와요. 예보는 이렇다는데 사람들은 어떻게 느끼는지 한눈에 볼 수 있어요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '현황판 카드',
          lines: ['기온·체감·강수·바람·습도·최저/최고·강수확률', '관측 시각과 출처(기상청) 표기', '정보가 없으면 "기상청 정보 없음"으로만 표시'],
        },
      },
      {
        text: '맵 빌딩 위 도트 전광판이 기온과 체감을 4초마다 번갈아 보여 줘요. 전광판을 누르면 현황판의 기상청 카드로 이동해요.',
        blocks: ['browser', 'fx'],
        links: [{ id: 'browser-fx' }],
        card: {
          title: '맵 전광판',
          lines: ['5x7 숫자·8x8 아이콘을 코드로 그려요(이미지 없음)', '데이터가 없거나 지연되면 "--°"', '체감이 기온과 같으면 기온만'],
        },
      },
      {
        text: '날씨 연출은 제보가 우선이에요. 그 지역 최근 60분 제보 중 2건 이상이 비·눈·바람이면 그 날씨를, 아니면 기상청 강수·풍속으로 정해요. 둘 다 없으면 맑음이고, 지연된 실황은 쓰지 않아요.',
        blocks: ['fx', 'browser'],
        links: [{ id: 'browser-fx' }],
        card: {
          title: '날씨 연출 (ADR-052)',
          lines: ['비·굵은 비·눈·바람을 코드 파티클과 화면 톤으로 표현', '제보가 기상청과 달라도 제보를 따라요', '휴대폰은 입자 수를 줄이고, 움직임 줄이기 설정이면 톤 위주'],
        },
      },
      {
        text: '기상청이 느려지거나 키가 없어도 서비스는 그대로예요. 해당 칸만 "정보 없음"이나 "지연"으로 바뀌고 제보·채팅은 계속 동작해요.',
        blocks: ['app', 'collector'],
        warn: ['kma'],
        links: [{ id: 'kma-collector' }],
        card: {
          title: '기상청 장애 시',
          lines: ['키가 없으면 기능을 끄고(KMA_PROVIDER=auto), 개발용 Mock도 있어요', '실패는 지수 백오프(최대 30분)로 재시도', '하네스 참고 정보와 날씨 연출에서는 지연 실황을 제외'],
        },
      },
    ],
  },
  {
    id: 'invite',
    title: '초대 방',
    steps: [
      {
        text: '방장이 지역과 유효시간(1·3·12시간)을 골라 POST /api/invite로 요청해요. 서버가 추측할 수 없는 긴 토큰을 만들어 초대 링크를 돌려줘요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '초대 방 만들기 (ADR-151·152)',
          lines: ['세션당 시간당 3개, 접속당 10개, 동시에 최대 50개까지', '토큰은 서버 메모리에만 있고 DB에는 저장하지 않아요', '공개 장소 목록·인원 통계에는 나타나지 않아요'],
        },
      },
      {
        text: '링크로 들어온 사람은 입장할 때 토큰을 검증받아요. 만료·정원(15명) 초과·내보내진 사람이면 사유와 함께 거절돼요. 관전은 없어요.',
        blocks: ['browser', 'app'],
        links: ENTRY,
        card: {
          title: '입장 검증',
          lines: ['정원 15명, 관전 없음', '내보내진 사람은 그 방에 다시 못 들어와요', '입장·옷 변경 때 서버가 같은 정장으로 덮어써요'],
        },
      },
      {
        text: '방 안은 사무실 맵이에요. 창밖에는 고른 지역의 날씨와 밤낮이 보이고, 날씨 제보는 그 지역 집계에 들어가요. 대화는 서버 메모리에만 있어요.',
        blocks: ['app', 'chatmem', 'redis', 'browser'],
        links: [{ id: 'app-chatmem' }, { id: 'app-redis' }, ...ENTRY_REV],
        card: {
          title: '사무실 맵 (ADR-153~157)',
          lines: ['비·눈·하늘·밤 연출은 창 영역에만 적용', '책상과 회의 테이블에서는 모니터를 보고 앉아요', '제보에는 초대 방 정보를 남기지 않아요'],
        },
      },
      {
        text: '방장은 다른 사람을 내보내거나 방을 일찍 닫을 수 있어요. 만료 5분 전에 알림이 가고, 시간이 끝나면 모두 공개 장소로 돌아가요.',
        blocks: ['app', 'browser'],
        links: ENTRY_REV,
        card: {
          title: '만료와 닫기',
          lines: ['10초마다 만료 검사, 닫히면 대화도 메모리에서 지워요', '방장이 나가도 방은 만료까지 유지(권한만 사라짐)', '서버가 다시 시작되면 열린 방이 닫힐 수 있어요'],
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
        text: '이때 들어온 제보는 규칙 정리기가 대신 정리해요(비·우산·추위·바람 같은 말). 규칙으로도 못 잡으면 폴백 카드가 되고, 이동·채팅·현황판·기상청 카드는 그대로 동작해요.',
        blocks: ['app'],
        warn: ['vllm'],
        links: [],
        card: {
          title: '규칙 정리기와 폴백 카드',
          lines: ['규칙 정리기 결과는 일반 제보처럼 집계에 들어가요(ADR-096)', '폴백(UNCLEAR)은 SQLite에만 저장, 집계·브로드캐스트 제외', '대기열 초과(16건)도 같은 경로'],
        },
      },
      {
        text: '개발·원격 환경에서는 같은 스키마를 내는 Mock 제공자로 바꿔 쓸 수 있어요. 설정으로 고르는 것이고 운영 중 자동 전환은 아니에요.',
        blocks: ['app'],
        links: [],
        card: {
          title: 'LLMHarnessProvider',
          lines: ['vLLM 호출부는 추상 인터페이스 뒤에 있어요', 'MockLLMProvider가 같은 JSON 스키마를 반환', '기상청 수집기도 같은 방식(Mock 제공자)'],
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
          lines: ['닉네임 + 자동 태그만 보여요', '캐릭터·옷 색 선택만 이 브라우저에 기억해요', '새 탭은 새 세션으로 시작해요'],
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
        text: '채팅은 DB에도 Redis에도 저장하지 않아요. 최근 100개를 30분 동안 서버 메모리에만 두었다가 사라지고, 재시작하면 모두 지워져요.',
        blocks: ['app', 'chatmem'],
        links: [{ id: 'app-chatmem' }],
        card: {
          title: '채팅 비저장 (ADR-051)',
          lines: ['입장 시 최근 기록을 보여 주기 위한 임시 메모리뿐', '기록 창에도 "채팅은 저장되지 않아요" 표시', '글은 textContent로만 그려 코드가 실행되지 않아요'],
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
  { area: '앱 서버', stack: 'Python 3.12 · FastAPI(REST·WebSocket) · uv · 제보 처리는 별도 워커 프로세스(Redis Stream·Pub/Sub)' },
  { area: '저장', stack: 'SQLite(제보 7일) · Redis(지역별 집계·쿨다운·기상청 캐시, 메모리 상한 64MB) · 채팅과 초대 방은 서버 메모리' },
  { area: '추론', stack: 'vLLM · Qwen3-4B-Instruct-2507 FP8 · Structured Outputs' },
  { area: '외부 데이터', stack: '기상청 단기예보 조회서비스(공공데이터포털) · 사람이 있는 지역을 서버가 10분마다 수집' },
  { area: '범위', stack: '서울 25구 + 경기 12시 = 37개 지역 · 장소 477곳(구·시 37, 오피스 지구 16, 역 424)' },
  { area: '네트워크', stack: 'Cloudflare Tunnel(공개) · Tailscale(서버 간 사설망)' },
  { area: '운영', stack: 'launchd(Mac) · systemd(WSL2) · UptimeRobot' },
  { area: '화풍·에셋', stack: 'PixelLab 생성 도트(캐릭터·옷·도시·빌딩·소품) · 전광판·이름판·날씨 연출은 코드 · 갈무리 Galmuri11' },
];

export const DECISIONS: Array<{ adr: string; title: string; why: string }> = [
  { adr: 'ADR-001', title: '추론과 앱 서버를 두 기기로 분리', why: 'Mac mini는 업무 머신이라 가볍게, 추론은 CUDA가 있는 Windows(WSL2)에서' },
  { adr: 'ADR-002', title: '이미지를 실시간 생성하지 않는다', why: '8GB VRAM에서 지연을 짧게 — 신호를 사전 제작 도트에 매핑' },
  { adr: 'ADR-004', title: '서버 간은 Tailscale, 공개는 Cloudflare Tunnel', why: '추론 포트를 외부에 열지 않고 포트포워딩도 없이' },
  { adr: 'ADR-018', title: '채팅과 제보를 분리', why: 'GPU 호출을 제보로 한정하고 잡담이 집계에 섞이지 않게' },
  { adr: 'ADR-025', title: '전체 공개 + 익명성', why: '로그인 없이 닉네임만으로, IP는 앱에 남기지 않기' },
  { adr: 'ADR-027', title: '남용은 Cloudflare 요청 제한으로', why: '앱이 IP를 몰라도 도배를 막는 가장 가벼운 방법' },
  { adr: 'ADR-036', title: 'vLLM 동시 호출 8건 + 대기 16건', why: '8건을 넘으면 어차피 줄을 서니 서버에서 세우고, 넘치면 즉시 폴백' },
  { adr: 'ADR-040', title: '캐릭터·도시 에셋을 PixelLab 생성 도트로', why: '귀여운 치비 비율과 도시 분위기를 일관된 화풍으로' },
  { adr: 'ADR-045', title: '맵은 한 화면 크기 유지', why: '모두가 서로를 항상 보고 휴대폰에서도 그대로 — 확장은 구역 이동으로' },
  { adr: 'ADR-047', title: '입장 후에도 외형 바꾸기', why: '서버가 값을 검증해 모두의 화면에 바로 반영(ADR-073에서 부위별 옷 조합으로 확대)' },
  { adr: 'ADR-050', title: '기상청 실황을 현황판·전광판에 함께', why: '"예보 vs 사람들 체감"이 이 서비스의 핵심이라 예보 쪽 기준값이 필요' },
  { adr: 'ADR-051', title: '채팅은 최근 100개·30분만 메모리에', why: '들어온 사람이 대화 흐름을 보되 대화 내용은 저장하지 않기' },
  { adr: 'ADR-052', title: '날씨 연출은 제보 다수 우선, 기상청이 기본값', why: '실제로 사람들이 느끼는 날씨가 중심, 제보가 없을 때만 기상청으로 채움' },
  { adr: 'ADR-080', title: '날씨는 구·시 단위로, 방은 장소마다', why: '같은 동네 날씨는 함께 모으고, 사람과 채팅은 장소별로 나눠 한 화면에 몰리지 않게' },
  { adr: 'ADR-096', title: '모델이 꺼져도 규칙 정리기로 제보를 받는다', why: '제보 창구를 닫지 않고, 비·우산 같은 뚜렷한 말은 규칙으로라도 집계에 반영' },
  { adr: 'ADR-120', title: '지하철역은 승강장 맵 하나를 노선색만 바꿔 공유', why: '424개 역을 하나하나 그리지 않고도 역마다 알아볼 수 있게' },
  { adr: 'ADR-135', title: '이동 속도는 평균으로 검사', why: '네트워크가 잠깐 몰려도 캐릭터가 뒤로 튕기지 않게' },
  { adr: 'ADR-138', title: '출퇴근 사람이 모이는 오피스 지구 장소', why: '업무지구 16곳을 기본 탭으로 두고, 지구마다 어울리는 맵 변형을 배정' },
  { adr: 'ADR-139', title: '내 위치로: 누를 때만, 좌표는 서버로 보내지 않기', why: '가까운 장소 찾기는 내 기기 안에서 계산' },
  { adr: 'ADR-151', title: '초대 전용 익명 사무실 방', why: '링크 유효시간이 끝나면 방과 대화가 사라지는 임시 방, 창밖은 실제 지역 날씨' },
  { adr: 'ADR-174', title: '제보는 접수 즉시 응답하고 워커가 처리', why: '모델을 기다리며 화면이 멈추지 않게 — Redis Stream 우편함 + 별도 워커, 워커가 없으면 웹이 직접 처리' },
];

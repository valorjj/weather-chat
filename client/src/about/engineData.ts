// '지하 기계실' 새 방(B2 하네스·B3 테스트·B6 장애 회고·B7 배포와 k8s·B8 결정 카드)과 층별 안내판 데이터(ADR-181·182).
// 사실의 출처: server/app/harness/·server/tests/harness/·.github/workflows/ci.yml·docs/04(ADR-177)·docs/08(9-3·9-5).
// engine.test.ts가 원문과 대조한다. 공개 페이지이므로 IP·포트·호스트명·비밀값은 넣지 않는다(data.test.ts가 이 모듈도 검사한다).
import { SCENARIOS } from './data';
import { EXPERIMENTS } from './labData';
import { CHAIRS, WINDOWS } from './resilienceData';

// ── 층별 안내판 ─────────────────────────────────────────────
export interface Room {
  /** about.html의 <section id> — 안내판 링크(#id)가 가리키는 곳 */
  id: string;
  floor: string;
  title: string;
  /** 안내판에 적는 핵심 숫자 한 줄 */
  key: string;
}

// 테스트 개수는 2026-12 기준으로 직접 센 값이다(pytest --collect-only, vitest run). 바꾸면 docs/03-progress.md에도 같이 적는다.
export const TESTS = { asOf: '2026-12', pytest: 956, harness: 214, vitest: 897, probe: 29 };

export const ROOMS: Room[] = [
  { id: 'room-b1', floor: 'B1', title: '구성도와 흐름', key: `${SCENARIOS.length}가지 시나리오` },
  { id: 'room-b2', floor: 'B2', title: '하네스와 답변 일관성', key: '8겹 방어선' },
  { id: 'room-b3', floor: 'B3', title: '테스트와 검증', key: `테스트 ${TESTS.pytest + TESTS.vitest}건` },
  { id: 'room-b4', floor: 'B4', title: '몰리거나 고장 나도', key: `동시 ${WINDOWS} · 대기 ${CHAIRS}` },
  { id: 'room-b5', floor: 'B5', title: '측정하고 실험했어요', key: `실험 ${EXPERIMENTS.length}개` },
  { id: 'room-b6', floor: 'B6', title: '장애 회고', key: '약 10시간 정지, 서비스는 열림' },
  { id: 'room-b7', floor: 'B7', title: '배포와 운영', key: 'CI 자동 · 배포 수동' },
  { id: 'room-b8', floor: 'B8', title: '설계 결정과 기술 스택', key: '결정 카드 4장' },
];

// ── 사이드 내비게이션(넓은 화면): 지상 섹션은 제목 id, 지하는 ROOMS ──
export const GROUND_NAV: Array<{ id: string; title: string }> = [
  { id: 'h-purpose', title: '왜 만들었나요' },
  { id: 'h-usage', title: '사용 방법' },
  { id: 'h-places', title: '장소와 맵' },
  { id: 'h-office', title: '초대 방' },
  { id: 'h-kma', title: '광장 날씨' },
  { id: 'h-assets', title: '에셋 제작' },
  { id: 'h-privacy', title: '개인정보' },
];
export const LOBBY_NAV = { id: 'basement', title: '기계실 입구' };

// ── B2 하네스: 8겹 방어선 ───────────────────────────────────
export interface Layer {
  name: string;
  /** 무엇을 막나(한 줄) */
  guards: string;
  /** 근거 코드(server/app/ 아래 파일명) */
  code: string;
  /** 한 걸음 더 */
  more: string;
}

export const HARNESS_LEAD =
  '사람의 자유로운 한 줄을 언제나 같은 모양의 데이터로 만들려고, 모델 앞뒤에 겹겹이 장치를 쌓았어요. 위에서 아래로 한 겹씩 통과해요.';
export const HARNESS_NOTE =
  '모델이 같은 문장에 매번 같은 답을 낸다고 믿지 않고, 틀려도 값이 스키마 밖으로 나가지 않게 가두는 쪽으로 설계했어요. 한 겹이 뚫려도 다음 겹이 잡도록요.';

export const LAYERS: Layer[] = [
  {
    name: '입력 길이·금칙어',
    guards: '120자를 넘는 글, 금칙어·URL·연락처 유도가 든 제보가 모델까지 가는 일',
    code: 'api/reports.py · moderation/filter.py',
    more: '닉네임·본문·위치 힌트 세 곳을 검사해서, 걸리면 422로 돌려보내요. 이때는 쿨다운도 쓰지 않아요.',
  },
  {
    name: '개인정보 마스킹',
    guards: '전화번호·동호수·도로명 주소가 모델과 저장소로 넘어가는 일',
    code: 'harness/preprocess.py',
    more: '모델에 보내기 전에 패턴을 ***로 가려요. 마스킹을 먼저 하고 길이를 자르니, 자르다 번호 일부가 남는 일도 없어요. "영하로 5도" 같은 숫자는 주소로 오해하지 않게 따로 걸렀어요.',
  },
  {
    name: 'Structured Outputs',
    guards: '모델이 스키마에 없는 값이나 JSON이 아닌 문장을 내는 일',
    code: 'harness/weather_report.schema.json · providers/vllm.py',
    more: 'JSON Schema를 vLLM에 넘겨 디코딩 단계에서 가둬요. 분위기 9종·예보 차이 5종·소품 7종이 모두 enum이라 스키마 밖의 값은 만들 수조차 없어요. 지역(37곳)은 모델에게 묻지 않고 서버가 정해요.',
  },
  {
    name: 'temperature 0.2 · few-shot',
    guards: '같은 문장인데 실행마다 분위기·소품이 달라지는 일',
    code: 'providers/vllm.py',
    more: '무작위성을 낮추고 모범 답안 9쌍(더위·비·추위·잡담·욕설 등)을 앞에 붙여요. 답안에는 지역 값이 없어요. 점검용 문장과 겹치지 않는 예시만 골랐어요.',
  },
  {
    name: '후처리·스키마 검증',
    guards: '길이 초과·중복 같은 사소하지만 화면을 깨는 값, 그리고 지역 값',
    code: 'harness/pipeline.py · harness/schema.py',
    more: '지역은 모델에게 묻지 않고 서버가 고른 값을 채워요(모델이 내도 버려요). 글자 수를 자르고 중복을 없앤 뒤 Pydantic(extra 금지·strict)으로 다시 검사해요. 하나라도 어긋나면 안전한 기본 카드로 바꿔요.',
  },
  {
    name: '뒤집힌 답 교정',
    guards: '"너무 더워요"를 "추워요"로 뒤집거나, 제보에 없는 분위기를 지어내는 일',
    code: 'harness/consistency.py · harness/gap.py',
    more: '제보의 더위·추위 어휘와 모델의 답이 반대면 어휘를 근거로 되돌리고, 근거 없는 습함·더위는 걷어 내요(test_consistency.py가 사례를 고정). 예보와의 차이는 모델이 아니라 서버가 기상청 실황과 규칙 표로 계산해요.',
  },
  {
    name: '타임아웃·규칙 정리기 폴백',
    guards: '모델이 느리거나 멈췄을 때 제보가 사라지거나 화면이 멈추는 일',
    code: 'harness/pipeline.py · providers/limited.py',
    more: '8초 안에 답이 없거나 연결이 안 되거나 대기열이 넘치면 규칙 정리기가 대신 정리해요. 규칙으로도 못 잡으면 UNCLEAR 기본 카드가 되고 집계에서 빠져요. 원인은 지표 라벨로 남겨요.',
  },
  {
    name: 'Mock provider',
    guards: '모델 서버에 못 닿는 곳에서 개발·테스트가 멈추는 일',
    code: 'harness/providers/base.py · providers/mock.py',
    more: 'vLLM 호출을 LLMHarnessProvider 인터페이스 뒤로 빼고, 같은 스키마를 내는 MockLLMProvider를 함께 유지해요. 테스트는 모델 없이 돌아요.',
  },
];

// ── B3 테스트: 도트 블록 피라미드 ───────────────────────────
export interface TestBlock {
  name: string;
  count: string;
  note: string;
}

export const TEST_PYRAMID: TestBlock[] = [
  {
    name: '실제 모델 프로브',
    count: `${TESTS.probe}건`,
    note: '진짜 모델 서버에 문장 29개를 보내 스키마 유효·기대 분위기를 봐요. 프롬프트를 바꿀 때 품질이 뒷걸음쳤는지 확인하고 실험 3·4에도 썼어요. 모델 서버가 필요해서 CI에는 넣지 않았어요.',
  },
  {
    name: '문서 숫자 대조·금지어 검사',
    count: '화면 숫자 = 문서 숫자',
    note: '이 페이지의 막대·표 숫자가 실험·진행 기록 원문과 같은지, IP·호스트·비밀값 같은 공개 금지 문자열이 없는지를 테스트가 지켜요(lab.test.ts·data.test.ts).',
  },
  {
    name: '단위·API 테스트',
    count: `pytest ${TESTS.pytest}건 · vitest ${TESTS.vitest}건`,
    note: `서버(하네스·방·저장소·기상청·API)와 클라이언트(화면 로직·도해)를 모델 없이 검사해요. 그중 하네스 폴더만 ${TESTS.harness}건이에요. 실제 vLLM이 필요한 테스트는 기본으로 제외해요.`,
  },
];

export const CI = {
  title: 'CI: push·PR마다 자동 실행',
  steps: ['ruff', 'pytest', 'tsc', 'vitest'],
  note: 'GitHub Actions 한 파일(.github/workflows/ci.yml)에 서버 job과 클라이언트 job이 나뉘어 있어요. 서버는 fakeredis로 돌아 Redis나 모델 서버 없이 돌아요. 첫 실행에서는 클라이언트 job이 깨졌어요. 에셋 생성 도구를 다시 돌려 결과가 같은지 보는 테스트가 Pillow를 쓰는데 러너에 없었고, 순수 Python으로 PNG를 다시 만드는 테스트가 느린 러너에서 5초 제한을 넘겼어요. 로컬과 같은 버전의 Pillow를 깔고, Linux 컨테이너에서도 다시 만든 그림이 바이트 단위로 같은지 확인한 뒤 고쳤어요. 지금은 push·PR마다 두 job 모두 통과해요.',
};

export const COUNT_NOTE = `${TESTS.asOf} 기준으로 직접 센 값이에요(pytest 수집 수, vitest 실행 수).`;

// ── B6 장애 회고 ────────────────────────────────────────────
export interface Beat {
  /** 때(시각은 써도 되고 주소류는 쓰지 않는다) */
  when: string;
  title: string;
  text: string;
  /** bad: 문제, safe: 서비스가 열려 있던 구간, fix: 조치, open: 복구·남은 일 */
  tone: 'bad' | 'safe' | 'fix' | 'open';
}

export const INCIDENT_TITLE = '2026-12-15 모델 서버가 약 10시간 멈춘 사고';
export const INCIDENT_LEAD = '잘 만든 안전망에도 감시가 닿지 않는 틈이 있다는 걸 배운 날이에요. 있었던 일을 있는 그대로 적어요.';
export const INCIDENT: Beat[] = [
  {
    when: '10:57',
    title: '증상: 제보가 규칙 정리기로 처리됐어요',
    text: '모델 서버 PC의 vLLM 엔진이 치명적 오류로 멈췄어요. 처리 중·대기 0건, GPU 기억 공간 0%라 부하와는 상관이 없었어요. 새 제보는 모두 규칙 정리기로 넘어갔어요.',
    tone: 'bad',
  },
  {
    when: '정지 내내',
    title: '그래도 서비스는 열려 있었어요',
    text: '이동·채팅·현황판·기상청 카드는 그대로였고, 제보도 규칙 정리기가 비·우산·추위 같은 뚜렷한 말은 집계에 넣었어요. 폴백을 설계해 둔 덕에 오류 화면은 없었어요.',
    tone: 'safe',
  },
  {
    when: '원인 추적 1',
    title: '종료 코드 0이라 재시작이 안 됐어요',
    text: '엔진이 죽자 API 서버가 종료 코드 0으로 끝났고, 서비스 설정이 Restart=on-failure라서 정상 종료로 보고 다시 띄우지 않았어요. 정지가 10시간이나 이어진 직접 원인이에요.',
    tone: 'bad',
  },
  {
    when: '원인 추적 2',
    title: 'GPU를 잃은 것으로 추정해요',
    text: '같은 시점에 WSL에서 GPU 라이브러리가 보이지 않았어요. Windows Update가 NVIDIA 드라이버를 자동으로 바꾸면서 WSL이 GPU를 잃은 것으로 추정해요. 확정은 아니에요.',
    tone: 'bad',
  },
  {
    when: '같은 날 밤',
    title: '재부팅 뒤 되살아났어요',
    text: '22시 무렵 Windows를 재부팅하자 vLLM이 다시 떴고 지표 수집도 정상으로 돌아왔어요. 이 복구를 확인한 뒤에 vLLM 실험을 시작했어요.',
    tone: 'open',
  },
  {
    when: '재발 방지',
    title: '두 가지를 정했어요',
    text: '① 서비스를 Restart=always와 시작 횟수 제한 없음으로: 정상 종료여도 15초마다 다시 시도하니 GPU가 돌아오면 저절로 복구돼요. ② Windows Update의 드라이버 자동 설치를 끄고, 드라이버는 직접 올려요.',
    tone: 'fix',
  },
  {
    when: '남은 한계',
    title: '외부 감시는 이 사고를 못 잡아요',
    text: '외부 감시(UptimeRobot)가 보는 상태 주소는 모델 서버가 내려가도 200이에요. 앱은 살아 있으니까요. 모델 상태를 감시에 반영하는 일은 아직 못 했어요.',
    tone: 'open',
  },
];

// ── B7 배포와 k8s ───────────────────────────────────────────
export const DEPLOY_LEAD = '코드가 서버에 올라가기까지의 길이에요. CI는 자동이고 배포(CD)는 일부러 사람이 해요.';
export const DEPLOY_FLOW: Array<{ step: string; text: string; auto: boolean }> = [
  { step: '푸시·PR', text: '변경을 올려요', auto: false },
  { step: 'CI', text: 'ruff · pytest · tsc · vitest', auto: true },
  { step: '사람이 배포', text: '배포 스크립트를 직접 실행', auto: false },
  { step: '재시작', text: '클라이언트 빌드 · 앱과 워커 재시작', auto: true },
  { step: '헬스체크', text: '실패하면 스크립트가 멈춰요', auto: true },
];
export const DEPLOY_NOTE =
  'CD를 자동으로 만들지 않은 이유는 단순해요. 배포 대상이 Mac 한 대이고 운영 중인 화면 파일을 그 자리에서 서빙하기 때문에, 자동 배포는 쓰고 있는 사람의 화면을 바로 바꿔요. 테스트가 통과해야 배포하는 습관은 CI가 지켜 주고, 마지막 한 걸음은 사람이 눌러요.';

export const K8S_TITLE = 'k8s를 쓰지 않은 이유, 그리고 쓴다면';
export const K8S_LEAD = '일부러 쓰지 않았고 로컬에서 실험해 보지도 않았어요. 개념은 알고 있고, 이 서비스 규모에서는 비용이 이득보다 크다고 판단했어요.';
export const K8S_WHY: string[] = [
  '메모리를 다른 업무와 나눠 쓰는 단일 서버예요. 오케스트레이터 자체가 먹는 메모리가 이득보다 커요.',
  '프로세스 감시는 launchd와 systemd로 충분했어요. 죽으면 다시 띄우는 것이 지금 필요한 전부예요.',
  '늘려야 하는 병목은 웹이 아니라 GPU 한 장이에요. 웹을 늘려도 GPU 앞의 줄은 그대로예요.',
];
export const K8S_IF: Array<{ unit: string; how: string }> = [
  { unit: 'web', how: 'Deployment: 상태가 없으니 개수만 늘리면 돼요' },
  { unit: 'worker', how: 'Deployment: 큐 길이를 보고 자동으로 늘리고 줄여요' },
  { unit: 'redis', how: 'StatefulSet: 저장 공간을 붙이고 메모리 상한을 유지해요' },
  { unit: 'vLLM', how: '따로 GPU 노드: 노드 셀렉터로 GPU 노드에만 올려요' },
];
export const K8S_NOTE = '쓴다면 이렇게 나눌 것이라는 설계 스케치예요. 실제로 돌려 본 구성은 아니에요.';

// ── B8 결정 카드 ────────────────────────────────────────────
export interface DecisionCard {
  adr: string;
  title: string;
  options: string;
  chosen: string;
  why: string;
}

export const CARDS: DecisionCard[] = [
  {
    adr: 'ADR-174',
    title: '제보 처리: 기다리게 할까, 접수부터 할까',
    options: '① 웹이 모델 답을 기다렸다 응답(기존) ② 앱 안 메모리 큐 ③ Redis Stream 큐 + 별도 워커',
    chosen: '③ 접수 즉시 202로 답하고, 워커가 처리한 뒤 Pub/Sub와 WebSocket으로 결과를 돌려줘요. 워커가 없으면 웹이 직접 처리해요.',
    why: '② 는 앱이 재시작되면 처리 중이던 제보를 잃고 Pub/Sub도 못 써요. 상시 프로세스 1개를 더 두는 비용은 감수했어요.',
  },
  {
    adr: 'ADR-096',
    title: '모델이 꺼졌을 때: 거절할까, 대신 정리할까',
    options: '① 오류로 거절 ② UNCLEAR 기본 카드만 ③ 규칙 정리기로 한 번 더 정리',
    chosen: '③ 연결 실패·타임아웃·대기열 초과면 같은 스키마를 내는 규칙 정리기로 정리해 집계에 넣고, 규칙도 못 잡으면 기본 카드로 끝내요.',
    why: '"비 와서 우산 챙겨야함" 제보가 오류처럼 보였던 일이 계기였어요. 규칙은 정확도가 낮아서, 흔한 표현만 잡도록 테스트로 고정했어요.',
  },
  {
    adr: 'ADR-051',
    title: '채팅: 저장할까, 메모리에만 둘까',
    options: '① DB에 저장 ② 아예 기억하지 않기 ③ 최근 것만 서버 메모리에',
    chosen: '③ 장소마다 최근 100개를 30분 동안만 서버 메모리에 두고, 재시작하면 사라져요. DB와 Redis에는 남기지 않아요.',
    why: '① 은 익명이라는 약속(ADR-025)과 맞지 않아요. ② 는 들어온 사람이 대화 흐름을 못 봐요. 둘 사이에서 가장 적게 남기는 길이에요.',
  },
  {
    adr: '실험 2 · ADR-178',
    title: 'prefix caching: 켜 둘까, 끌까',
    options: '① 켜 두기(기본) ② 끄고 같은 부하로 재 보기',
    chosen: '① 켜 둬요. 껐더니 요청 하나가 GPU 기억 공간의 37.9%를 써서 실제 동시 처리가 2건이 되고, 동시 8에서 폴백이 50%가 됐어요.',
    why: '모든 요청이 같은 안내문(약 2.1k 토큰)을 써서 이 기능이 기억 공간을 나눠 쓰게 해 줘요. 이 GPU에서 동시 8은 설정값이 아니라 이 기능 덕분이에요.',
  },
];

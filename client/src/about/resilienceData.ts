// '몰리거나 고장 나도' 도해 4종(ADR-174-2)의 데이터. 수치는 docs/03-progress.md·04-decisions.md의 실측·설계값만 쓴다.
// 공개 페이지이므로 IP·포트·호스트명·비밀값은 넣지 않는다(data.test.ts가 이 모듈도 검사한다).

/** ① GPU 매표소: LimitedProvider 동시 8 / 대기 16 (ADR-036) */
export const WINDOWS = 8;
export const CHAIRS = 16;
/** 비동기 도입 후: 처리 중 + 대기 작업이 이 수 이상이면 큐에 넣지 않고 웹이 바로 규칙 정리기로 (ADR-174-4) */
export const BACKLOG_LIMIT = WINDOWS + CHAIRS;
export const MAX_VISITORS = 40;
export const DEFAULT_VISITORS = 12;
export const VISITOR_PRESETS: Array<{ label: string; n: number }> = [
  { label: '한산 3명', n: 3 },
  { label: '보통 12명', n: 12 },
  { label: '붐빔 28명', n: 28 },
  { label: '최대 40명', n: 40 },
];

/** ② 3단 안전망 계단 */
export type StairNode = 'entry' | 'vllm' | 'rules' | 'card';
export interface Hop {
  node: StairNode;
  ok: boolean;
  /** 이 칸에서 일어난 일(짧게) */
  note: string;
}
export interface Fault {
  id: string;
  /** 버튼 글자 */
  label: string;
  /** 결과 설명(쉬운 말) */
  caption: string;
  hops: Hop[];
}
export const STAIRS: Array<{ node: StairNode; title: string; sub: string }> = [
  { node: 'vllm', title: '1단 AI 정리', sub: 'vLLM · 가장 똑똑해요' },
  { node: 'rules', title: '2단 규칙 정리기', sub: '비·우산·추위 같은 말' },
  { node: 'card', title: '3단 기본 카드', sub: 'UNCLEAR · 집계 제외' },
];
export const ENTRY_LABEL = '제보 접수';
export const FAULTS: Fault[] = [
  {
    id: 'normal',
    label: '정상',
    caption: '워커가 AI에게 맡기고, 결과를 스키마로 다시 검증한 뒤 그대로 집계해요.',
    hops: [
      { node: 'entry', ok: true, note: '접수' },
      { node: 'vllm', ok: true, note: '정리 성공' },
    ],
  },
  {
    id: 'slow',
    label: '8초 초과',
    caption: 'AI가 8초 안에 답하지 못하면 기다리지 않고 규칙 정리기가 대신 정리해 집계에 넣어요.',
    hops: [
      { node: 'entry', ok: true, note: '접수' },
      { node: 'vllm', ok: false, note: '8초 초과' },
      { node: 'rules', ok: true, note: '규칙으로 정리' },
    ],
  },
  {
    id: 'gpudown',
    label: 'GPU 꺼짐',
    caption: 'Windows PC의 모델 서버가 꺼져 있어도 제보 창구는 닫히지 않아요. 규칙 정리기가 받아요.',
    hops: [
      { node: 'entry', ok: true, note: '접수' },
      { node: 'vllm', ok: false, note: '연결 안 됨' },
      { node: 'rules', ok: true, note: '규칙으로 정리' },
    ],
  },
  {
    id: 'busy',
    label: '줄이 꽉 참',
    caption: '처리 중·대기 작업이 24건(동시 8 + 대기 16) 이상이면 큐에 넣지 않고 웹이 바로 규칙 정리기로 처리해요. 줄이 무한히 길어지지 않아요.',
    hops: [
      { node: 'entry', ok: true, note: '24건 이상' },
      { node: 'rules', ok: true, note: '바로 규칙으로' },
    ],
  },
  {
    id: 'noworker',
    label: '워커 꺼짐',
    caption: '워커의 생존 신호가 없거나 Redis에 오류가 나면 웹이 예전처럼 직접 처리해요. 워커가 없어도 서비스는 똑같이 동작해요.',
    hops: [
      { node: 'entry', ok: true, note: '웹이 직접' },
      { node: 'vllm', ok: true, note: '정리 성공' },
    ],
  },
  {
    id: 'norule',
    label: '규칙도 못 잡음',
    caption: 'AI도 규칙도 정리하지 못하면 "정리 도우미가 쉬는 중" 기본 카드가 돼요. 집계에서는 빠지지만 오류 화면은 아니에요.',
    hops: [
      { node: 'entry', ok: true, note: '접수' },
      { node: 'vllm', ok: false, note: '연결 안 됨' },
      { node: 'rules', ok: false, note: '못 잡음' },
      { node: 'card', ok: true, note: '기본 카드' },
    ],
  },
  {
    id: 'schema',
    label: '엉뚱한 답',
    caption: 'AI의 답이 스키마에 맞지 않으면 쓰지 않고 곧바로 기본 카드로 바꿔요. 이상한 값이 화면에 닿지 않아요.',
    hops: [
      { node: 'entry', ok: true, note: '접수' },
      { node: 'vllm', ok: false, note: '스키마 어긋남' },
      { node: 'card', ok: true, note: '기본 카드' },
    ],
  },
];

/** ③ 실측 부하 막대 그래프 — 값은 03-progress.md 항목 8(부하 점검) 표와 정확히 같다 */
export interface Bar {
  name: string;
  value: number;
  /** 화면에 적는 값(원본 표기) */
  text: string;
}
export interface BarRow {
  label: string;
  bars: Bar[];
}
export interface BarGroup {
  id: string;
  title: string;
  /** 측정 조건 한 줄 */
  condition: string;
  /** 막대 100%에 해당하는 값 */
  max: number;
  /** 기준선(예: 8초 제한) */
  mark?: { value: number; label: string };
  rows: BarRow[];
}
export const BAR_GROUPS: BarGroup[] = [
  {
    id: 'gpu',
    title: '동시에 제보가 몰리면: AI 정리 응답 시간(ms)',
    condition: '측정: Mac에서 vLLM으로 직접 호출, 타임아웃 8초, 동시 N건을 한꺼번에 시작, 폴백(8초 초과) 0%',
    max: 8000,
    mark: { value: 8000, label: '8초 제한' },
    rows: [
      { label: '1건', bars: [{ name: 'p50', value: 2144, text: '2144' }, { name: 'p95', value: 2447, text: '2447' }] },
      { label: '8건', bars: [{ name: 'p50', value: 2555, text: '2555' }, { name: 'p95', value: 2804, text: '2804' }] },
      { label: '16건', bars: [{ name: 'p50', value: 3877, text: '3877' }, { name: 'p95', value: 5353, text: '5353' }] },
      { label: '24건', bars: [{ name: 'p50', value: 5183, text: '5183' }, { name: 'p95', value: 7692, text: '7692' }] },
    ],
  },
  {
    id: 'backpressure',
    title: '상한을 넘은 제보: 기다리지 않고 바로 빠진 비율(%)',
    condition: '측정: 동시 8·대기 16 상한 적용 후, 넘친 건은 즉시 규칙 정리기 폴백, 시간 초과 폴백 0건',
    max: 100,
    rows: [
      { label: '24건', bars: [{ name: '빠짐', value: 0, text: '0/48 (0%)' }] },
      { label: '32건', bars: [{ name: '빠짐', value: 25, text: '8/32 (25%)' }] },
      { label: '40건', bars: [{ name: '빠짐', value: 40, text: '16/40 (40%)' }] },
    ],
  },
  {
    id: 'ws',
    title: '광장 실시간: 서버 처리 왕복 시간(ms)',
    condition: '측정: 가상 사용자 25명이 180초 동안 이동·채팅, 같은 Mac 안 로컬 연결(네트워크 지연 제외), 끊김·오류 0',
    max: 12,
    rows: [
      { label: '이동', bars: [{ name: 'p50', value: 3.7, text: '3.7' }, { name: 'p95', value: 9.9, text: '9.9' }] },
      { label: '채팅', bars: [{ name: 'p50', value: 4.6, text: '4.6' }, { name: 'p95', value: 10.6, text: '10.6' }] },
    ],
  },
  {
    id: 'schema',
    title: '정리 결과 품질: 스키마가 맞는 비율(%)',
    condition: '측정: 실제 vLLM에 프로브 제보 21건을 보낸 결과, 성공 100%·폴백 0%',
    max: 100,
    rows: [{ label: '21건', bars: [{ name: '유효', value: 100, text: '100%' }] }],
  },
];

/** ④ 비동기 전/후 */
export const BEFORE = {
  title: '전: 제보 후 기다려요',
  nodes: ['나', '웹 서버', 'AI'],
  note: '제보 창이 2~3초 멈춰 있다가(길면 최대 8초) 결과가 와요.',
  bar: '내 화면이 멈춘 시간 = AI가 정리하는 시간',
};
export const AFTER = {
  title: '후: 접수부터 해요',
  /** 번호 순서대로. 위 줄 왼→오, 아래 줄 오→왼 */
  nodes: [
    { n: 1, title: '나', sub: '제보 보내기' },
    { n: 2, title: '웹 서버', sub: '접수! 바로 응답' },
    { n: 3, title: '우편함', sub: 'Redis Stream' },
    { n: 4, title: '워커', sub: 'AI 호출·저장·집계' },
    { n: 5, title: '방송', sub: 'Redis Pub/Sub' },
    { n: 6, title: '웹 → 나', sub: 'WebSocket 결과' },
  ],
  note: '접수는 바로 끝나고, 정리는 뒤에서 해요. 결과가 오면 같은 창이 결과 카드로 바뀌어요.',
  bars: [
    { text: '접수', kind: 'fast' },
    { text: '뒤에서 정리 중 (화면은 자유)', kind: 'wait' },
    { text: '결과 도착', kind: 'done' },
  ],
};

export const GLOSSARY: Array<{ term: string; plain: string }> = [
  { term: '세마포어', plain: '동시에 들어갈 수 있는 자리 수를 정해 두는 장치예요. 여기서는 GPU 창구 8칸이에요.' },
  { term: '역압', plain: '밀려들 때 무작정 받지 않고 "지금은 어려워요" 하고 되돌리는 방법이에요. 대기 의자 16칸이 차면 넘친 사람은 빠른 창구로 가요.' },
  { term: 'Redis Stream', plain: '작업을 순서대로 쌓아 두는 우편함이에요. 워커가 하나씩 꺼내 가요.' },
  { term: '소비자 그룹', plain: '같은 우편함을 나눠 맡은 일꾼 모임이에요. 한 작업은 그룹 안에서 한 명만 가져가요.' },
  { term: 'Pub/Sub', plain: '"끝났어요" 하고 방송하면 듣고 있는 쪽이 바로 받는 알림 방식이에요.' },
  { term: '단계적 저하', plain: '고장이 나면 전부 멈추는 대신, 한 단계씩 단순한 방법으로 내려가 서비스를 이어 가는 설계예요.' },
];

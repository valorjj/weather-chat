// 'vLLM 실험실' 섹션 데이터. 수치는 docs/15-experiments.md(실험 1~4)의 표 값만 쓴다(labData.test.ts가 원문과 대조).
// 공개 페이지이므로 IP·포트·호스트명·비밀값은 넣지 않는다(data.test.ts가 이 모듈도 검사한다).

export const LAB_CONDITION = '측정 조건: RTX 4060 Ti 8GB 한 장, Qwen3-4B(FP8), 동시 1건·8건 부하, 한 번에 변수 하나만 바꿔서 앱 지연(p50)과 vLLM 내부 지표를 함께 기록';
export const LAB_MONITORING = 'Prometheus가 앱과 vLLM의 지표를 모으고 Grafana로 그려 봐요. 바깥에는 열어 두지 않고 내부에서만 봐요.';

export interface LabBar {
  name: string;
  value: number;
  /** 화면에 적는 값(원본 표기) */
  text: string;
  /** 막대 색 구분: base(기준) · test(바꾼 쪽) */
  tone: 'base' | 'test';
}
export interface LabRow {
  label: string;
  bars: LabBar[];
}
export interface LabChart {
  title: string;
  /** 막대 100%에 해당하는 값 */
  max: number;
  rows: LabRow[];
}
export interface Experiment {
  id: string;
  title: string;
  /** 한 줄 질문(가설) */
  question: string;
  charts: LabChart[];
  /** 한 줄 결론 */
  verdict: string;
  /** 운영 반영 상태 */
  status: string;
}

export const EXPERIMENTS: Experiment[] = [
  {
    id: 'kv',
    title: '실험 1. 동시 8건, 정말 버틸까?',
    question: '계산해 보면 GPU 기억 공간(KV 캐시 6,144토큰)에는 동시 3건밖에 안 들어가요. 그런데 8건이 몰리면 밀려나지 않을까?',
    charts: [
      {
        title: 'GPU 기억 공간(KV 캐시) 최대 사용률(%)',
        max: 100,
        rows: [
          { label: '동시 1', bars: [{ name: '사용률', value: 37.9, text: '37.9%', tone: 'base' }] },
          { label: '동시 8', bars: [{ name: '사용률', value: 60, text: '60.0%', tone: 'base' }] },
          { label: '동시 12', bars: [{ name: '사용률', value: 57.9, text: '57.9%', tone: 'base' }] },
        ],
      },
    ],
    verdict: '가설 기각. 모든 요청이 같은 안내문(시스템 프롬프트)을 쓰니 prefix caching이 그 기억을 서로 나눠 써서, 동시 8건도 60%에 밀려남 0건이었어요.',
    status: '실험 결과 · 설정 변경 없음',
  },
  {
    id: 'nocache',
    title: '실험 2. prefix caching을 끄면?',
    question: '공통 안내문을 나눠 쓰는 기능(prefix caching)을 끄면 얼마나 느려질까?',
    charts: [
      {
        title: '실제로 동시에 처리한 최대 건수',
        max: 8,
        rows: [{ label: '동시 8', bars: [
          { name: '켜짐', value: 8, text: '8건', tone: 'base' },
          { name: '꺼짐', value: 2, text: '2건', tone: 'test' },
        ] }],
      },
      {
        title: '동시 8건 응답 시간 p50(ms)',
        max: 8000,
        rows: [{ label: 'p50', bars: [
          { name: '켜짐', value: 2688, text: '2688', tone: 'base' },
          { name: '꺼짐', value: 7523, text: '7523', tone: 'test' },
        ] }],
      },
      {
        title: '8초를 넘겨 규칙 정리기로 넘어간 비율(%)',
        max: 100,
        rows: [{ label: '폴백', bars: [
          { name: '켜짐', value: 0, text: '0/24 (0%)', tone: 'base' },
          { name: '꺼짐', value: 50, text: '12/24 (50%)', tone: 'test' },
        ] }],
      },
    ],
    verdict: 'prefix caching은 선택이 아니라 전제 조건이에요. 끄면 기억 공간이 2건에서 가득 차 나머지가 줄을 서요.',
    status: '실험 결과 · 실험 뒤 원래대로(켜짐) 되돌림',
  },
  {
    id: 'prompt',
    title: '실험 3. 안내문을 줄이면 빨라질까?',
    question: '시스템 프롬프트와 예시(few-shot)를 줄이면 응답이 빨라질까?',
    charts: [
      {
        title: '요청당 프롬프트 길이(토큰, 동시 8건)',
        max: 2200,
        rows: [{ label: '길이', bars: [
          { name: '기준', value: 2163, text: '2163', tone: 'base' },
          { name: '예시 5', value: 1668, text: '1668', tone: 'test' },
          { name: '+압축', value: 1386, text: '1386', tone: 'test' },
        ] }],
      },
      {
        title: '동시 8건 응답 시간 p50(ms)',
        max: 3000,
        rows: [{ label: 'p50', bars: [
          { name: '기준', value: 2781, text: '2781', tone: 'base' },
          { name: '예시 5', value: 2590, text: '2590', tone: 'test' },
          { name: '+압축', value: 2567, text: '2567', tone: 'test' },
        ] }],
      },
    ],
    verdict: '프롬프트를 22~36% 줄여도 p50은 거의 그대로예요. 앞부분은 캐시가 대신 계산해 줘서, 시간 대부분이 답을 쓰는(출력) 데 쓰여요.',
    status: '실험 결과 · 운영에는 아직 반영하지 않음',
  },
  {
    id: 'output',
    title: '실험 4. 답을 짧게 쓰게 하면?',
    question: '서버가 어차피 덮어쓰는 지역 필드를 AI 출력에서 빼 봤더니 빨랐어요. 그대로 운영에 적용하고 같은 날 다시 재면 같은 효과가 나올까?',
    charts: [
      {
        title: '요청당 출력 길이(토큰)',
        max: 100,
        rows: [
          { label: '동시 1', bars: [
            { name: '적용 전', value: 93, text: '93', tone: 'base' },
            { name: '적용 후', value: 79, text: '79', tone: 'test' },
          ] },
          { label: '동시 8', bars: [
            { name: '적용 전', value: 97, text: '97', tone: 'base' },
            { name: '적용 후', value: 76, text: '76', tone: 'test' },
          ] },
        ],
      },
      {
        title: '응답 시간 p50(ms)',
        max: 3000,
        rows: [
          { label: '동시 1', bars: [
            { name: '적용 전', value: 2019, text: '2019', tone: 'base' },
            { name: '적용 후', value: 1667, text: '1667', tone: 'test' },
          ] },
          { label: '동시 8', bars: [
            { name: '적용 전', value: 2576, text: '2576', tone: 'base' },
            { name: '적용 후', value: 2039, text: '2039', tone: 'test' },
          ] },
        ],
      },
    ],
    verdict: '출력이 93~97 → 76~79토큰으로 줄자 p50이 17~21% 줄었어요(실험 때 21~26%보다는 작아요). 폴백·밀려남은 0건, 정리 품질은 같았어요.',
    status: '운영 적용(2026-12-16) 후 다시 잰 값',
  },
];

export interface Shot {
  file: string;
  title: string;
  alt: string;
  /** 무엇을 보면 되는지 */
  caption: string;
}
/** 실제 모니터링 화면(2026-12-15 21:45~23:15 KST). 범례만 남기고 주소·계정이 보이는 영역은 잘라 냈다. */
export const SHOTS: Shot[] = [
  {
    file: 'vllm-running-waiting.png',
    title: '처리 중·대기 요청 수',
    alt: 'Grafana 그래프: 22시 40분 무렵 대기 요청이 최대 4까지 쌓이고, 23시 이후에는 처리 중 요청이 최대 8까지 오르내린다',
    caption: '22:40~22:45 = 실험 2. 처리 중은 2에 묶이고 대기(노랑)가 쌓여요. 23:00 이후 = 실험 3·4. 처리 중이 8까지 올라도 대기는 거의 없어요.',
  },
  {
    file: 'vllm-kv-cache.png',
    title: 'KV 캐시 사용률',
    alt: 'Grafana 그래프: 22시 40분 무렵 KV 캐시 사용률이 약 75%까지 올라 머물고, 23시 이후에는 0~45% 사이를 오간다',
    caption: '22:40~22:45 = 실험 2. 75%에서 더 못 올라가요(3번째 요청은 들어갈 자리가 없어요). 23:00 이후는 동시 8건인데도 40% 안팎이에요.',
  },
  {
    file: 'vllm-ttft.png',
    title: 'TTFT (첫 글자가 나오기까지)',
    alt: 'Grafana 그래프: 22시 40분 무렵 첫 토큰까지의 시간이 7초 넘게 급등했다가 내려오고, 22시 56분 이후에는 1초 아래로 낮다',
    caption: '22:40~22:45 = 실험 2. 첫 글자까지 걸리는 시간이 7초 넘게 치솟아요. 23:00 이후 = 실험 3·4. 1초 아래로 낮아요.',
  },
  {
    file: 'vllm-prefix-hit.png',
    title: 'prefix cache 적중률',
    alt: 'Grafana 그래프: 적중률이 22시 20분에 거의 100%까지 오르고, 실험 2 동안 0%까지 내려가며, 22시 56분 이후 다시 100% 가까이 유지된다',
    caption: '캐시를 끈 실험 2 구간 동안 적중률이 0%까지 내려갔다가, 다시 켠 22:56쯤부터 100% 가까이 돌아와요.',
  },
  {
    file: 'vllm-e2e-latency.png',
    title: '요청이 끝나기까지(e2e) 지연',
    alt: 'Grafana 그래프: 22시 43분 무렵 지연 p95가 10초 가까이 치솟고, 이후 점차 내려와 23시 이후에는 2초대에서 5초 사이를 오간다',
    caption: '22:43 무렵 = 실험 2. 지연이 10초 가까이 치솟아요. 23:00 이후 = 실험 3·4. 2초대(p50)에서 움직여요.',
  },
];

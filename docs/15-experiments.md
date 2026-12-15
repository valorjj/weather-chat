# 15. vLLM 실험 기록 (ADR-172 ③)

한 번에 한 변수만 바꾸고, 앱 지연(p50/p95)과 vLLM 내부 지표(`/metrics`)를 함께 기록한다. 공개 서비스와 같은 vLLM을 쓰므로 짧게 돌린다.

- 부하: `server/scripts/vllm_concurrency.py`(실제 하네스 경로, `LimitedProvider` 동시 8·대기 16 포함, 프로브 샘플 문장)
- 내부 지표: 부하 중 vLLM `/metrics`를 0.25초마다 읽어 최대값(running·waiting·KV 사용률)과 증가분(preemption·토큰·prefix 캐시·TTFT·대기 시간)을 계산(일회용 스크립트, 주소 출력 없음)

## 실험 1: KV 캐시 6,144토큰에서 동시 8이 버티나 (2026-12-15)

- **배경:** 재기동 로그에 KV 캐시 96블록 x 64 = **6,144토큰**(4,096토큰 요청 기준 동시 1.5배). 요청이 약 2.2k 토큰이면 단순 계산상 동시 약 3건만 들어가는데 설정은 `--max-num-seqs 8`·앱 세마포어 8 → preemption(밀려남)이 날 것이라는 가설.
- **조건:** vLLM 0.35.0, Qwen3-4B-Instruct-2507-FP8, `--max-model-len 4096 --gpu-memory-utilization 0.8 --max-num-seqs 8`, prefix caching 켜짐(기본), RTX 4060 Ti 8GB(Marlin weight-only FP8 — 이 GPU는 FP8 연산 미지원).

| 동시 | 건수 | p50 | p95 | 폴백 | vLLM 최대 running / waiting | 최대 KV 사용률 | preemption | prefix 적중 | 평균 TTFT |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 8 | 2151ms | 3142ms | 0 | 1 / 1 | 37.9% | 0 | 85.5% | 174ms |
| 8 | 24 | 2688ms | 3049ms | 0 | 8 / 1 | 60.0% | 0 | 97.6% | 360ms |
| 12 | 24 | 2879ms | 4873ms | 0 | 8 / 0 | 57.9% | 0 | 97.6% | 217ms |

요청당 평균 프롬프트 2,161~2,164토큰(문서의 '약 1.5k'보다 큼), 출력 약 100토큰.

- **결론: 가설 기각.** 동시 8에서도 KV 60%, preemption 0. 프롬프트의 약 2.1k 토큰이 모든 요청에 같은 시스템 프롬프트·few-shot이라 **prefix caching으로 KV 블록을 공유**하고(적중 97.6%), 요청마다 따로 드는 건 제보 본문 + 출력 약 150토큰뿐이다. 즉 이 GPU에서 동시 8이 가능한 이유가 prefix caching이다.
- **동시 12:** vLLM 쪽 running은 8에서 멈추고 waiting 0 — 초과분은 앱 세마포어(`LimitedProvider`)에서 기다린다. 줄이 GPU가 아니라 앱에 서므로(역압) p95만 길어진다(4.9초).
- **동시 1의 KV 37.9%:** 한 요청의 프롬프트(약 34블록)만으로 이 정도. 적중 85.5%는 첫 요청이 캐시를 채우는 비용.
- **다음 후보:** (a) prefix caching을 끄고 같은 부하 → preemption·TTFT 증가를 실측(가설: 동시 3 근처부터 preemption) — vLLM 재기동 필요(Windows 작업). (b) 시스템 프롬프트를 줄여 동시 1 TTFT·KV를 줄이기. (c) 출력 토큰(평균 100) 줄이기 → p50의 대부분인 decode 시간 단축.

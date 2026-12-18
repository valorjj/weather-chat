# 14. vLLM 측정 — 앱 지표 + Prometheus + Grafana (ADR-172·173)

모델 서버 PC(WSL)에서 Prometheus(수집)와 Grafana(대시보드)를 docker 없이 systemd 서비스(`weatherchat-prometheus`·`weatherchat-grafana`)로 돌린다(ADR-195, 2026-12-18부터. 그 전에는 Mac 한 대의 OrbStack 컨테이너). 모든 포트는 127.0.0.1 전용이다.

## 구조

```
FastAPI(8080, 공개)   ─ 지표 전용 127.0.0.1:9108 (/metrics) ─┐
제보 워커             ─ 지표 전용 127.0.0.1:9109 ────────────┤
vLLM(같은 PC, tailnet IP:8000) ─ /metrics ────────────────────┤→ Prometheus(127.0.0.1:9090, 15일) → Grafana(127.0.0.1:3000)
```

- 앱 지표는 공개 사이트 경로로 나가지 않는다. `WC_METRICS_PORT`(기본 9108, 0이면 끔)·`WC_METRICS_HOST`(기본 127.0.0.1)로 별도 포트에서만 연다. 0.0.0.0·Tailscale IP로 바꾸지 않는다.
- vLLM 주소는 `server/.env`의 `WC_VLLM_BASE_URL`에만 있다(이 PC tailnet IP, ADR-193). `infra/monitoring/gen-targets.sh`가 그 값에서 호스트:포트만 뽑아 gitignore된 `infra/monitoring/targets/vllm.json`을 만든다(값은 출력하지 않음). Prometheus 설정은 이 파일을 설정 파일 기준 상대 경로(`../targets/vllm.json`)로 읽는다.

## 설치·시작·중지

```bash
sudo infra/systemd/install-monitoring.sh    # 처음 한 번(다시 실행해도 됨). 고정 버전 받기·sha256 확인·gen-targets·유닛 설치·시작
sudo systemctl restart weatherchat-prometheus weatherchat-grafana
sudo systemctl stop weatherchat-prometheus weatherchat-grafana     # 중지(데이터 유지)
sudo systemctl reload weatherchat-prometheus                       # prometheus.yml·targets 바꾼 뒤
```

- 버전: Prometheus 3.5.0, Grafana 12.1.1(Mac 컨테이너와 같은 버전). 바이너리는 `/opt/weatherchat-monitoring/`, 데이터는 `/var/lib/weatherchat-prometheus`·`/var/lib/weatherchat-grafana`.
- vLLM 주소가 바뀌면 `infra/monitoring/gen-targets.sh` 후 reload.
- 접속: 이 PC에서는 <http://127.0.0.1:9090>(Status → Targets), <http://127.0.0.1:3000>(대시보드 'weather-chat vLLM'). **Mac에서**는 SSH 포트 포워딩으로 연다: `ssh -N -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 <WSL_USER>@<모델서버-호스트>`(Tailscale SSH) 뒤 Mac 브라우저에서 같은 주소.
- Grafana 로그인은 `admin` + `infra/monitoring/.env`의 `GF_SECURITY_ADMIN_PASSWORD`(gitignore, 600, 값은 문서·채팅에 남기지 않는다). 익명 접근은 꺼져 있다(401 확인). 플러그인 사전 설치는 끔(`GF_PLUGINS_PREINSTALL_DISABLED`).
- 보관: Prometheus 15일, 수집 간격 5초. 메모리 상한: 각 서비스 `MemoryMax=384M`. 시험 기동 실측 Prometheus 약 80MB·Grafana 약 245MB.
- 재부팅 뒤 자동 시작(enabled). Mac의 15일치 옛 기록은 옮기지 않았다.

## 운영 반영 절차 (사용자 승인 후)

1. 앱 재배포: `infra/systemd/redeploy.sh`.
2. `curl -s 127.0.0.1:9108/metrics | grep wc_harness` 로 확인, Prometheus Targets 에서 `weather-chat-app`·`weather-chat-worker`·`vllm` 이 UP.
3. Grafana 대시보드에서 앱 패널 값 확인. 제보가 들어오면 요청/분·지연이 쌓인다.

## 앱 지표 (이름·라벨)

| 지표 | 라벨 | 뜻 |
|---|---|---|
| `wc_harness_requests_total` | outcome(llm/rules/fallback), reason | reason: `ok`·`empty_text`·`busy`·`timeout`·`http_error`·`connect_error`·`bad_response`·`schema_invalid`·`postprocess`·`provider_error` |
| `wc_harness_duration_seconds` | - | 하네스 전체 지연(예비 경로 포함), 버킷 0.25~10초 |
| `wc_vllm_http_duration_seconds` | model, status(ok/error) | vLLM HTTP 호출만(세마포어 대기 제외) |
| `wc_vllm_semaphore_wait_seconds` | - | 동시 호출 상한 대기 시간 |
| `wc_vllm_inflight` / `wc_vllm_waiting` | - | 처리 중 / 대기 중 요청 수(Gauge) |
| `wc_vllm_prompt_tokens` / `wc_vllm_completion_tokens` | model | 응답 `usage` 토큰 히스토그램(없으면 건너뜀) |

제보 비동기 처리(ADR-175) 지표: `wc_report_queue_depth`(Gauge, 미처리), `wc_report_queue_wait_seconds`·`wc_report_e2e_seconds`(Histogram, 워커 9109), `wc_report_path_total{path}`(웹 9108: async·inline_busy·inline_no_worker). 하네스·vLLM 지표는 워커 프로세스에서 쌓이므로 Prometheus 가 `weather-chat-worker`(127.0.0.1:9109)도 긁는다(Targets 에서 UP 확인).

사용자 글·닉네임·IP·지역은 라벨에 넣지 않는다(테스트가 허용 라벨 집합을 검사). Mock 제공자도 요청 수·전체 지연이 쌓인다(vLLM 전용 지표는 vLLM 제공자일 때만).

## 알려진 문제: vLLM `/metrics` 수집이 멈춤 (2026-12-15, T87 실측)

> **갱신(2026-12-15 22:13):** 드라이버 사고(ADR-177) 뒤 Windows 재부팅 후에는 MTU 설정 없이 `/metrics`(약 54KB)가 45ms에 오고 Prometheus `vllm` target UP. 재부팅 전 큰 응답 멈춤은 같은 시점 드라이버·네트워크 이상과 겹쳤을 가능성이 있다. 다시 멈추면 아래 대책을 쓴다. 대시보드 vLLM 지표 이름은 실제 응답(v0.35.0)과 대조해 모두 일치(`inter_token_latency_seconds`·`kv_cache_usage_perc`·`*_total`). 기동 시 KV 캐시는 96블록 x 64 = 6,144토큰(로그: 4,096토큰 요청 기준 동시 1.5배) — 동시 8 부하에서도 prefix caching 공유로 KV 60%·preemption 0 확인(`15-experiments.md` 실험 1).

Mac → Windows(WSL) vLLM 으로 **큰 응답(약 1.2KB 초과)이 오지 않는다**. `/v1/models`(480B)·`/docs`(1KB)·`/health`는 되지만 `/metrics`(약 58KB)·`/openapi.json` 은 헤더(200)만 오고 본문이 멈춘다. Mac 쪽에서 Tailscale 경로로 DF 핑을 보내면 약 1180바이트 payload 까지만 통과(utun MTU 는 1280 이라고 보고하지만 실제 경로는 더 작음) → 경로 MTU 불일치로 큰 TCP 세그먼트가 버려지는 것으로 보인다. 추론 응답(수백 B)은 영향이 작지만 `/metrics` 는 수집할 수 없다.

고칠 곳은 Windows(WSL) 쪽이다(사용자 작업): WSL 에서 `sudo ip link set dev tailscale0 mtu 1100`(재부팅 시 풀림, systemd 서비스로 고정) 또는 `sudo iptables -t mangle -A OUTPUT -o tailscale0 -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --set-mss 1000`. 적용 뒤 `curl -s -m 10 http://<vLLM>/metrics | wc -c` 가 수만 바이트로 끝나는지 보고, Prometheus Targets 의 `vllm` 이 UP 이 되는지 확인한다.

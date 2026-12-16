[![CI](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml/badge.svg)](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml)

# weather-chat (체감날씨)

> **EN:** A web service that turns free-form "how does the weather feel right now" reports into schema-constrained data with a vLLM Structured Outputs harness, and shows them in a 2D pixel-art plaza (walking avatars, speech bubbles, a live word board). Built solo as a portfolio: LLM harness design, a queue + worker + rule-based fallback, measured vLLM experiments, and CI.

사람들이 남긴 체감날씨 한 줄("바람 불어서 체감 영하 같아요")을 vLLM Structured Outputs 하네스로 정형 데이터로 바꾸고, 2D 도트 광장(캐릭터 이동·말풍선·현황판·날씨 소품)으로 보여 주는 웹 서비스입니다. 서울 25개 구, 경기 12개 시, 지하철역, 업무지구마다 광장이 하나씩 있어요.

- 운영 주소: https://weather.markflowing.com
- 소개 페이지(구성도·실험·장애 회고): https://weather.markflowing.com/about

![광장 화면: 강남·테헤란로 (로컬 Mock 구성에서 캡처)](docs/images/plaza.png)

## 30초 요약

| 축 | 무엇을 했나 | 근거 코드·문서 | /about |
|---|---|---|---|
| 대용량 트래픽 | **몰릴 때를 설계하고 측정**했습니다(실제 대규모 트래픽을 받아 본 것은 아닙니다). 제보를 Redis Stream에 접수하고 202로 바로 답한 뒤 별도 워커가 처리, GPU 앞 동시 8·대기 16 제한, 넘치면 규칙 정리기로 우회. 방 입장 인원·이동·채팅 간격 제한. | `server/app/reportjobs.py`, `server/app/worker.py`, `server/app/harness/providers/limited.py`, `tools/loadtest_room.py`, ADR-174·175 | [B4](https://weather.markflowing.com/about#room-b4) |
| CI/CD · k8s | CI는 GitHub Actions로 push·PR마다 ruff·pytest·tsc·vitest 자동 실행. **CD는 의도적으로 수동**(배포 스크립트 + 헬스체크). k8s는 쓰지 않았고 이유와 "쓴다면" 설계 스케치만 적었습니다(단일 서버, 병목은 웹이 아니라 GPU 한 장). | `.github/workflows/ci.yml`, `infra/launchd/`, ADR-180·181 | [B7](https://weather.markflowing.com/about#room-b7) |
| vLLM | RTX 4060 Ti 8GB 한 장에 Qwen3-4B FP8 서빙. 실험 4개: KV 캐시·동시성·prefix caching(끄면 실제 동시 처리 8건 → 2건, 폴백 0% → 50%)·프롬프트/출력 길이. Prometheus + Grafana로 측정. | `docs/15-experiments.md`, `docs/14-monitoring.md`, `server/scripts/vllm_*.py`, `infra/monitoring/` | [B5](https://weather.markflowing.com/about#room-b5) |
| 하네스 | 모델 앞뒤에 8겹 방어선: 입력 길이·금칙어 → 개인정보 마스킹 → Structured Outputs(enum 스키마) → temperature 0.2·few-shot → 후처리·Pydantic 검증 → 뒤집힌 답 교정 → 타임아웃·폴백 → Mock provider. | `server/app/harness/`, `server/app/harness/weather_report.schema.json`, `server/app/moderation/`, `docs/02-architecture.md` | [B2](https://weather.markflowing.com/about#room-b2) |
| 테스트 · 검증 | pytest 950건, vitest 896건(2026-12 기준, 모델 서버 없이 실행). 실제 모델에 문장 29개를 보내는 프로브로 프롬프트 변경의 품질 회귀 확인. 문서 숫자와 화면 숫자 대조 테스트. | `server/tests/`, `client/src/**/*.test.ts`, `server/scripts/probe_samples.json` | [B3](https://weather.markflowing.com/about#room-b3) |
| 답변 일관성 | 같은 문장에 같은 답이 나오도록 temperature 0.2, few-shot 9쌍, enum 고정, 지역은 모델 값을 버리고 서버 값으로 덮어쓰기, 기상청 값과 비교한 예보 차이는 코드로 계산. 점검 문장 기대 분위기 일치 96%(27/28, 실험 3 기준선). | `server/app/harness/consistency.py`, `server/app/harness/gap.py`, `server/app/harness/pipeline.py`, `docs/15-experiments.md` | [B2](https://weather.markflowing.com/about#room-b2) |

모델 서버가 약 10시간 멈췄던 사고와 대응(서비스는 규칙 정리기로 계속 열려 있었음)은 [B6 장애 회고](https://weather.markflowing.com/about#room-b6)에 있습니다.

## 아키텍처

```mermaid
flowchart LR
  B["브라우저<br/>Phaser 3 · TypeScript"]
  W["FastAPI<br/>웹 · REST · WebSocket"]
  S[("Redis Stream<br/>제보 작업 큐")]
  K["제보 워커<br/>(별도 프로세스)"]
  V["vLLM<br/>모델 서버 PC · Structured Outputs"]
  R["규칙 정리기<br/>폴백"]
  P[("Redis Pub/Sub<br/>결과 이벤트")]
  D[("SQLite<br/>제보 · 하네스 로그")]
  M["기상청 단기예보"]
  G["Prometheus · Grafana"]

  B -- "제보 (HTTP) / 이동·채팅 (WS)" --> W
  W -- "접수 → 202" --> S
  S -- "XREADGROUP" --> K
  K -- "JSON Schema 강제" --> V
  K -. "타임아웃 · 연결 실패 · 대기열 초과" .-> R
  K -- "결과 PUBLISH" --> P
  P --> W
  W -- "결과 · 현황판 방송" --> B
  K --> D
  W --> D
  M --> W
  W -. "워커가 없으면 직접 처리" .-> V
  W -. "/metrics" .-> G
```

자세한 규격(JSON Schema, 방 상태, 하네스 파이프라인)은 [`docs/02-architecture.md`](docs/02-architecture.md).

## 로컬 실행 (GPU 없이 Mock으로)

모델 서버가 없어도 `MockLLMProvider`가 같은 스키마의 결과를 내므로 전체 흐름을 돌려 볼 수 있습니다. 요구: [uv](https://docs.astral.sh/uv/), Node.js, Python 3.12(uv가 받아 줍니다). Redis는 필요 없습니다(`WC_USE_FAKE_REDIS=true`).

```bash
# 터미널 1: 서버 (http://127.0.0.1:8080)
cd server
uv sync
WC_USE_FAKE_REDIS=true uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

```bash
# 터미널 2: 클라이언트 (http://localhost:5173, /api·/ws는 8080으로 프록시)
cd client
npm install
npm run dev
```

```bash
curl localhost:8080/api/health   # {"status":"ok","llm_provider":"mock",...}
```

브라우저에서 `http://localhost:5173`을 열고 장소를 고른 뒤 닉네임으로 입장합니다. 기상청 키가 없으면 날씨 카드만 꺼지고 나머지는 그대로 동작합니다. 설정 목록은 `server/.env.example`입니다. 실제 vLLM을 쓰려면 `server/.env`에서 `WC_LLM_PROVIDER=vllm`, `WC_VLLM_BASE_URL`, `WC_VLLM_MODEL`을 설정합니다.

## 테스트

```bash
cd server && uv run pytest -q && uv run ruff check     # 모델 서버·Redis 없이 실행 (fakeredis, Mock)
cd client && npm run typecheck && npm test              # tsc, vitest
```

- 일부 클라이언트 테스트는 에셋 생성 도구(`tools/*.py`)를 다시 돌려 결과가 같은지 보므로 Python의 Pillow가 필요합니다(`pip install pillow==11.3.0`, CI와 같은 버전).
- 실제 vLLM이 필요한 테스트(`-m vllm`)는 기본으로 제외됩니다.
- CI(`.github/workflows/ci.yml`): push·PR마다 서버 job(ruff, pytest)과 클라이언트 job(tsc, vitest)이 실행됩니다.

## 저장소 지도

| 경로 | 내용 |
|---|---|
| `client/` | 웹 클라이언트. Vite + TypeScript + Phaser 3. `src/game`(광장 씬), `src/ui`(DOM UI), `src/net`(REST·WS), `src/about`(소개 페이지), `src/board`(건의함) |
| `server/` | FastAPI 백엔드. `app/harness`(vLLM 하네스·스키마·Mock), `app/room`(WebSocket 방), `app/store`(SQLite·Redis), `app/kma`(기상청), `app/moderation`(금칙어), `app/regions`(지역), `tests/`, `scripts/`(vLLM 실험·프로브) |
| `tools/` | 에셋 생성·합성 스크립트(Python)와 PixelLab 원본 응답 데이터(`third_party/`) |
| `infra/` | `launchd/`(상시 실행·배포 스크립트), `monitoring/`(Prometheus·Grafana), `redis.conf` |
| `docs/` | 계획·설계·진행·결정 기록 (아래) |
| `.github/workflows/` | CI |

### docs/

| 문서 | 내용 |
|---|---|
| [`01-plan.md`](docs/01-plan.md) | 프로젝트 목표와 MVP 로드맵 |
| [`02-architecture.md`](docs/02-architecture.md) | 시스템 구성, 하네스 파이프라인, `WeatherReportHarnessOutput` JSON Schema |
| [`03-progress.md`](docs/03-progress.md) | 태스크(T번호)별 구현·검증 기록 |
| [`04-decisions.md`](docs/04-decisions.md) | 설계 결정 기록(ADR-001~184). 왜 그렇게 정했는지와 버린 선택지 |
| [`05-design-policy.md`](docs/05-design-policy.md) | 도트 톤, 서비스 말투, 익명성·안전 정책 |
| [`06-assets-2d.md`](docs/06-assets-2d.md) | 2D 에셋 규격과 에셋 키 규칙 |
| [`07-tasks.md`](docs/07-tasks.md) | 초기 프로토타입 태스크 명세(서브세션 위임용) |
| [`08-model-server-setup.md`](docs/08-model-server-setup.md) | 모델 서버 PC 연결·자동 복구 체크리스트(Tailscale, WSL2, vLLM) |
| [`09-wardrobe.md`](docs/09-wardrobe.md) | 꾸미기 옷 목록 |
| [`10-regions.md`](docs/10-regions.md) | 지역 확대(서울 전역, 경기 남부) |
| [`11-feedback-board.md`](docs/11-feedback-board.md) | 건의함 |
| [`12-business-districts.md`](docs/12-business-districts.md) | 업무지구 광장 |
| [`13-invite-office.md`](docs/13-invite-office.md) | 초대 전용 익명방 |
| [`14-monitoring.md`](docs/14-monitoring.md) | 앱 지표 + Prometheus + Grafana |
| [`15-experiments.md`](docs/15-experiments.md) | vLLM 실험 4개의 조건·결과·결론 |

## 운영 (참고)

Mac 한 대에서 FastAPI가 빌드된 클라이언트(`client/dist`)와 `/api`, `/ws`를 함께 서빙하고, Cloudflare Tunnel이 `127.0.0.1:8080`을 공개합니다. 사용자 LaunchAgent(`infra/launchd/install.sh`, `redeploy.sh`)로 상시 실행하며 로그인·재부팅 시 자동 기동, 비정상 종료 시 재시작됩니다. 반드시 `127.0.0.1`로 바인딩합니다(ADR-024). 모델 서버는 별도 Windows PC에서 Tailscale 너머로 연결합니다. 제보는 기본 7일 뒤 자동 삭제됩니다(ADR-026).

## 개발 방식

Claude Code로 개발했습니다. 메인 세션(Opus)이 설계·결정 기록(ADR)·리뷰를 맡고, 서브세션(Sonnet)이 단위 작업의 구현·테스트를 맡으며 결과를 `docs/`에 남기는 구조입니다([`CLAUDE.md`](CLAUDE.md)). 모든 결정과 검증 기록이 `docs/03-progress.md`와 `docs/04-decisions.md`에 그대로 남아 있습니다.

## 라이선스

- **코드와 문서: MIT** — [`LICENSE`](LICENSE), Copyright (c) 2026 valorjj.
- **에셋(그림)과 원본 응답 데이터: 저작권 보유(All rights reserved)** — `client/public/assets/`의 캐릭터·맵·소품·옷·도시 그림(유료 도구 생성물 포함)과 `tools/third_party/`의 PixelLab 원본 데이터는 MIT 대상이 아닙니다. 무단 복제·재배포, 다른 서비스나 상업적 이용, AI 학습용 사용을 금지합니다. 범위와 영문 안내는 [`ASSETS-LICENSE.md`](ASSETS-LICENSE.md).
- 글꼴(Galmuri11, SIL OFL 1.1) 등 외부 자료는 각자의 라이선스를 따릅니다: [`client/public/assets/CREDITS.md`](client/public/assets/CREDITS.md).

# 03. 진행상황 기록 (Progress Log)

## 현재 상태

- **단계:** Phase 1 — 프로젝트 초기화 및 설계 문서 확정
- **완료:**
  - GitHub 빈 저장소 생성 (`valorjj/weather-chat`)
  - 핵심 방향 확정: 체감날씨 제보 + vLLM 정형 하네스 + 2D 도트 강남구 단일 방
  - 프로젝트 기준 문서(`CLAUDE.md`, `docs/01~06`) 초안 작성
  - (2026-12-08) 프로토타입 뼈대 결정 확정: ADR-005~019
    - 백엔드 FastAPI + uv / 저장소 SQLite + Redis(Homebrew 네이티브)
    - 클라이언트 Phaser 3 + Vite + TypeScript(바닐라 DOM UI)
    - 방 정원 20명, 초과 시 관람 모드 / 이동은 타일 단위 + 서버 검증
    - 에셋 규격: 타일 16x16(2배 렌더), 캐릭터 16x32, 소품 16x16, CC0 → 유료 제작 에셋 교체
    - 소품 활성화: 60분 내 서로 다른 2명 / 채팅·제보 분리 입력 / 제보 5분에 1회

  - (2026-12-08) 태스크 명세(`docs/07-tasks.md`)·통신 규격(`02-architecture.md` §4~5) 작성 및 1차 자체 검토 반영
    - 정본 스키마 파일 분리, 폴백 카드 고정값·집계 제외, 후처리 보정 규칙 명시
    - WS 메시지 보강(`promote_rejected`, `board_updated`, 오류 코드), 이동 간격 서버 100ms/클라 120ms
    - Phaser 정수 배율(`scale.mode NONE`), 화면 레이아웃, 맵 오브젝트 좌표 규칙, 캐릭터 시트 배치 규칙
    - `main.py` 파일 소유권(T4·T5만 수정)·병렬 순서(T1∥T6, T2∥T3, T4→T5) 정리
  - (2026-12-08) T1 서버 기반 완료: `server/`(uv, Python 3.12) 설정·`create_app` 팩토리·`/api/health`·`NullBroadcaster`, `infra/redis.conf`, `.gitignore`, `README.md`. `uv run pytest` 9개 통과, `ruff check` 무경고, uvicorn 기동 후 `/api/health` → `{"status":"ok","llm_provider":"mock"}` 확인.
  - (2026-12-08) T6 클라이언트 기반 완료: `client/`(Vite 8 + TS strict + Phaser 3.90, vitest), `manifest.ts`·`protocol/`·`net/{ws,api,session}.ts`·`BootScene`(맵 ground만), `tools/gen_placeholder_assets.py`(결정적 출력 확인). `npm run assets/typecheck/build/test` 통과(테스트 9개: 에셋 PNG 크기·맵 레이어/오브젝트·결정성, ws 재접속 백오프·join, api 헤더·429, session). dev 서버로 캔버스 480x320 → 960x640(정수 2배) 선명 렌더 확인. 메모: `@types/node` 미설치(허용 목록 준수)라 `assets.test.ts`만 tsconfig에서 제외(vitest로는 실행됨).
  - (2026-12-08) T2 하네스 완료: `server/app/harness/`(정본 스키마 JSON, Pydantic strict 모델·폴백, 전처리·PII 마스킹, Mock/vLLM 제공자, `run_harness`·후처리 보정, `build_provider`). 테스트 `server/tests/harness/` 75개(정본↔Pydantic 일치·경계 샘플, 마스킹, mock 결정성, MockTransport 정상/비JSON/스키마위반/타임아웃/5xx→폴백, 후처리). 전체 `pytest` 118 통과(vllm 마커 제외), `ruff check` 무경고. 메모: 마스킹을 자르기보다 먼저 수행(전화번호 일부 잔존 방지), 모델은 `strict=True`(불리언 문자열 거부).
  - (2026-12-08) T3 저장·집계 완료: `server/app/store/{sqlite_repo,realtime}.py`, `aggregator.py`, `moderation/`. fakeredis 기반 테스트, 설계·스키마 변경 없음.
  - (2026-12-08) 메인 세션 T2·T3 검토: 전체 `pytest` 123 통과·`ruff` 무경고 재확인, 정본 스키마 = 문서 §3 일치 확인. 도로명 주소 마스킹이 "영하로 5도"·"0도로 3시간째"를 지우던 오탐 수정(숫자 뒤 단위 제외) + 회귀 테스트 5개 추가.
  - (2026-12-08) T4 제보·현황판 API 완료: `server/app/api/{reports,board}.py`, `main.py` lifespan(SQLite repo·RealtimeStore·provider 조립/정리, `app.state.clock` 주입 시계). §5.2 처리 순서 준수, 422는 쿨다운 미소모. `server/tests/api/` 12개 포함 전체 `pytest` 138 통과, `ruff` 무경고, uvicorn+curl로 201→429→`/api/board` 확인. 설계 변경 없음.

## 다음 할 일 (Next Actions)

1. [ ] M4 Mac mini ↔ Windows 11 간 Tailscale 설치 및 상호 ping/포트 접근 확인
2. [ ] Windows 11 WSL2 환경에 vLLM 설치 및 8GB VRAM용 경량 모델 서빙 테스트
3. [ ] Mac mini에서 vLLM Structured Outputs 호출 테스트 스크립트 작성
4. [ ] 프로토타입 뼈대 구현 — 태스크 명세 `docs/07-tasks.md` (T1~T8), 통신 규격 `docs/02-architecture.md` §4~5
   - [x] T1 서버 기반 / [x] T2 하네스 / [x] T3 저장·집계 / [x] T4 제보·현황판 API / [x] T5 방 WebSocket (`room/{tilemap,manager,ws}.py`·lifespan 주기 작업. pytest 167개 통과·ruff 무경고, 실제 맵+uvicorn에 `websockets` 클라이언트 2개로 join·move·chat 확인)
   - [x] T6 클라이언트 기반+플레이스홀더 / [~] T7 광장 씬·UI (구현 완료, 서버 연동 확인 대기: typecheck·build·vitest 16개 통과, 내장 브라우저에서 모달·패널·제보 429 카운트다운·말풍선을 가짜 WebSocket으로 확인. 실제 멀티플레이는 T5 서버와 함께 T8에서 확인) / [ ] T8 통합 점검
5. [ ] 실제 CC0 16x16 에셋으로 교체(사용자 선정) → 이후 유료 제작 에셋으로 교체 (ADR-012)

## 이슈 / 메모

- Mac mini는 다른 업무 프로그램과 메모리를 나눠 쓰므로 경량 스택 및 OrbStack 메모리 상한 관리 필요

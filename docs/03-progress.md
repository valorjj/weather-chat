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
  - (2026-12-08) T5 방 WebSocket 완료 및 메인 세션 검토: 전체 `pytest` 167 통과, 재접속 대체 시 이전 연결 정리가 새 연결을 지우지 않음(동일성 검사) 확인.
  - (2026-12-08) T8 통합 점검(메인 세션, 내장 브라우저 3탭, `WC_USE_FAKE_REDIS=true`·mock·`WC_ROOM_CAPACITY=2`, 실행 설정 `.claude/launch.json`): 시나리오 ①~⑥ 모두 통과, 서버 오류 로그·브라우저 콘솔 오류 없음.
    - ① 방향키·클릭 이동이 다른 탭에 동기화 ② 말풍선 표시, 금칙어 채팅 거부 안내 ③ 3번째 탭 관람 모드 → 1명 퇴장 후 '입장하기'로 승격
    - ④ 서로 다른 2명이 "비가 갑자기 와요" 제보 → 1건일 때 소품 비활성, 2건째 우산 활성(현황판·맵 거치대 표시), 다른 탭에 `report_added` 반영 ⑤ 같은 탭 재제보 429 + 4:58 카운트다운 ⑥ 새로고침 후 같은 session_id로 player 재입장
    - 발견된 개선점(기능 오류 아님): 관람 배너가 빈자리가 생겨도 "정원이 가득 찼어요 (1/2)" 문구 유지 / 새로고침 시 닉네임을 다시 입력해야 함 / 소품 거치대에 받침 타일이 없어 소품 위치가 눈에 덜 띔 / 화면이 1280px보다 좁으면 현황판 패널이 잘림 / mock 키워드가 조사 포함("비가")
    - (2026-12-08) 실제 Redis 점검 완료: Homebrew Redis 8.12.1 설치, `redis-server infra/redis.conf`(64MB·allkeys-lru·스냅샷 끔 적용 확인) + `.claude/launch.json`의 `server` 구성(기본 설정, 정원 20). 서로 다른 2세션 제보 201·201, 재제보 429(`retry_after_seconds` 300) → `active_props=[UMBRELLA]`, 키 TTL(쿨다운 300초, 집계 3900초), 메모리 1.29MB. WebSocket 2개 join(player) 후 REST 제보 → 양쪽 `report_added` 수신. 서버 오류 로그 없음. 점검용 SQLite·Redis 데이터는 삭제.
    - → 해결 (2026-12-08, 서브세션): 개선점 5건 모두 수정. ① 관람 배너 `spectatorMessage`(빈자리: "빈자리가 생겼어요 (n/정원) — 지금 입장할 수 있어요"+입장하기 / 만석: 기존 문구, 정원은 서버 값) ② ADR-022 `client/src/net/nickname.ts`(welcome 시 session/localStorage 저장, 로드 시 자동 재입장·모달 미리 채움, invalid_nickname이면 세션 값 삭제, 저장소 예외 무시) ③ `props/stand.png` 16x16 받침(생성기·manifest `STAND_KEY`·PlazaScene이 6곳 항상 렌더, 소품은 위 depth) ④ ADR-021 CSS 미디어쿼리(<1280px에서 패널 960px 폭으로 캔버스 아래) ⑤ MockLLMProvider가 규칙별 정규 키워드("비","칼바람","추위","눈길","후덥지근","무난")만 출력.
    - 검증: `pytest` 173 통과·`ruff` 무경고, 클라이언트 `assets/typecheck/build/test`(24 테스트, nickname·banner 신규) 통과. 내장 브라우저(server-t8+client)로 1300px(우측 패널)/1000px(패널 아래, 가로 스크롤 없음), 새로고침 모달 없이 재입장, 새 탭 모달에 마지막 닉네임 미리 채움, 받침 6개와 우산이 받침 위 표시, 정원 2에서 3번째 탭 관람 후 1명 퇴장 시 배너 문구·버튼 전환 확인.
  - (2026-12-08) Cloudflare 설정(ADR-023·024): Tunnel 생성, Mac mini에 `cloudflared` launchd 서비스 등록(서울 엣지 연결 4개 확인), 공개 호스트명 `weather.markflowing.com` → CNAME 자동 생성. 앱 서버 미실행 상태라 현재 HTTPS 502(정상). 로그상 `localhost`가 `[::1]`로 해석되므로 Service를 `http://127.0.0.1:8080`으로 수정 완료. 터널 경유 테스트: `https://weather.markflowing.com/api/health`·`/api/board` 200, `wss://…/ws/room` join(welcome·player)·chat 왕복 성공, 앱 서버 종료 시 502 확인. `/`는 아직 404(정적 서빙 전).

## 다음 할 일 (Next Actions)

1. [x] M4 Mac mini ↔ Windows 11 간 Tailscale 설치 및 상호 ping/포트 접근 확인 (2026-12-09: Tailscale을 WSL2 안에 설치, 기기 `<모델서버-호스트>`. Mac→WSL 직접 연결 3ms, 처음 수 회만 DERP Tokyo 경유) — 절차: [`docs/08-model-server-setup.md`](08-model-server-setup.md)
2. [x] Windows 11 WSL2 환경에 vLLM 설치 및 8GB VRAM용 경량 모델 서빙 테스트 (2026-12-09: Windows 11 새로 설치 → 드라이버 KMD 621.40 → WSL2 Ubuntu 24.04(systemd) → vLLM 0.35.0 / torch 2.14.0+cu132. 모델 `Qwen/Qwen3-4B-Instruct-2507-FP8`, served-name `weather-harness`, `--max-model-len 4096 --gpu-memory-utilization 0.8 --max-num-seqs 8`, `--host` tailnet IP. Windows 화면이 VRAM 1245MiB 사용 → 0.85는 위험해 0.8. 첫 기동 실패 원인 `Python.h` 없음 → `python3.12-dev` 설치로 해결, 08 문서 반영. 최종 모델은 미결정)
3. [ ] Mac mini에서 vLLM Structured Outputs 호출 테스트 스크립트 작성 — 스크립트 준비 완료(`server/scripts/vllm_probe.py` + `probe_samples.json` 21개, 테스트 `tests/probe/`, pytest 191개·ruff 통과). 실행: `cd server && uv run python scripts/vllm_probe.py --base-url http://<IP>:8000/v1 --model <served-name>` (mock 점검 `--provider mock`; 종료코드 연결실패 2·폴백률>20% 1; 결과 `server/data/probe-*.json`). **실제 vLLM 결과(2026-12-09, Qwen3-4B-Instruct-2507-FP8)**: 21개 성공 100%·폴백 0%·원시 스키마 유효 100%, 지연 p50 2356ms/p95 2681ms/max 2857ms, 기대치 일치 90%(불일치: #11 미세먼지→CHILLY_WIND·마스크 누락, #19 욕설 safety_flag 미검출 — 실제 앱은 금칙어 필터가 LLM 전에 차단). 그 외 관찰: '더워'→MILD_OK, 소나기에 장갑·코트, 영하에 마스크 등 소품 과다 → 프롬프트 개선 후보. 이어서 `server/.env`(gitignore)로 앱을 vllm 전환, Redis + `app` 구성으로 기동 후 `https://weather.markflowing.com/` 에서 입장→제보 1건(실제 모델 결과 '쌀쌀한 바람') 확인. 터널 530 원인: 토큰 파일 미생성 → 사용자가 직접 복구
4. [x] 프로토타입 뼈대 구현 — 태스크 명세 `docs/07-tasks.md` (T1~T8), 통신 규격 `docs/02-architecture.md` §4~5
   - [x] T1 서버 기반 / [x] T2 하네스 / [x] T3 저장·집계 / [x] T4 제보·현황판 API / [x] T5 방 WebSocket (`room/{tilemap,manager,ws}.py`·lifespan 주기 작업. pytest 167개 통과·ruff 무경고, 실제 맵+uvicorn에 `websockets` 클라이언트 2개로 join·move·chat 확인)
   - [x] T6 클라이언트 기반+플레이스홀더 / [x] T7 광장 씬·UI / [x] T8 통합 점검 (fake Redis + 실제 Redis 모두 확인)
5. [ ] 외부 공개 준비: ~~FastAPI가 빌드된 클라이언트까지 단일 출처로 서빙~~ ✅(T9, 아래), 앱 서버 상시 실행 여부·공개 범위(Access) 결정
   - [x] T9 단일 출처 서빙: `app/static.py`(`ClientStaticFiles`, `WC_CLIENT_DIST_PATH` 기본 `../client/dist`), API·WS 라우트 우선, 해시 번들 immutable·index.html no-cache·그 외 `/assets/**` max-age=300, dist 없으면 경고+`/` 안내 404. `test_static.py` 9개. pytest 182개·ruff 통과, client build·typecheck·test(24) 통과. fake Redis로 127.0.0.1:8080 실행 후 `curl -I https://weather.markflowing.com/` 200 text/html, 내장 브라우저로 입장→캐릭터 표시→제보 1건 접수 확인(서버 종료, 임시 SQLite 삭제). README "공개 실행" 절·`.claude/launch.json` `app` 구성 추가.
   - [x] 제보 7일 자동 삭제(ADR-026, 2026-12-09): `REPORT_RETENTION_DAYS`(기본 7), `SqliteReportRepo.delete_older_than`, lifespan 정리 태스크(기동 시 1회 + 1시간마다). `tests/store/test_retention.py` 4개(경계 정확히 7일 유지/+1초 삭제, 0·음수 비활성, 주입 시계). `pytest` 195 통과·`ruff` 무경고, client typecheck·test(24) 통과.
   - [x] Mac 상시 실행(ADR-028, 2026-12-09): `infra/launchd/{com.weatherchat.redis.plist,com.weatherchat.app.plist,install.sh,uninstall.sh,redeploy.sh}`·README '상시 실행' 절. 사용자가 `install.sh` 실행(수동 Redis 종료 후) — redis 등록은 직후 I/O 오류(bootout 직후 경합 추정)로 한 번 실패해 `launchctl bootstrap`을 수동으로 다시 실행해 해결. 검증: 두 서비스 `state = running`, 앱이 Redis보다 먼저 떠도 기동(Redis 연결 오류 로그만 남기고 이후 정상), 공개 `/api/health` = `{"status":"ok","llm_provider":"vllm"}`, `/` 200 text/html, `launchctl kickstart -k` 후 복구, 앱 프로세스 `kill` 후 KeepAlive 재기동(runs=3, 헬스 정상, 터널 경유도 정상). 자동 로그인 설정은 사용자 몫. 개선 후보: install.sh의 bootout 직후 bootstrap 재시도 로직.
6. [ ] 실제 CC0 16x16 에셋으로 교체(사용자 선정) → 이후 유료 제작 에셋으로 교체 (ADR-012)
   - [x] (2026-12-09, 서브세션 client-assets) ADR-031·032 구현: Galmuri11(woff2 505KB, OFL.txt) `client/public/assets/fonts/` + `manifest.ts`의 `FONT` + `assets/fonts.ts`(`loadGameFont`: FontFace 등록·`document.fonts.load`, 3초 제한·실패 시 시스템 폰트 폴백)를 `main.ts`에서 게임 시작 전에 대기. 이름표·말풍선(DOM 오버레이 `#labels`)에 `--pixel-font`·11px·line-height 14px·굵기 400(비트맵 폰트 가짜 볼드 제거). Kenney Tiny Town 1.1(CC0, 사용자가 직접 내려받음)에서 바닥(돌판 #109)·잔디(#0)·수풀(#5)·작은 나무(#28)·표지판(#83)을 `tools/build_cc0_tiles.py`로 조립해 `tiles/placeholder_tiles.png`(80x16, 규격 불변)를 교체 — 맵 JSON·충돌 레이어 변경 없음. 원본·License.txt는 `tools/third_party/kenney_tiny_town/`, 출처는 `client/public/assets/CREDITS.md`. `gen_placeholder_assets.py`는 `--tiles` 없이는 타일을 덮어쓰지 않음. 검증: client build·typecheck·test(28) 통과, 서버 pytest 202 통과/1 실패(`test_vllm_request_shape_and_success` — 다른 서브세션이 수정 중인 `harness/providers/vllm.py` 관련, 이 작업과 무관), 내장 브라우저(5173)에서 입장·이동으로 확인(폰트 `Galmuri11:loaded`, 타일·나무·표지판 선명). 날씨 소품 6종·거치대 받침·캐릭터는 Tiny Town에 해당 그림이 없어 플레이스홀더 유지.
   - [x] (2026-12-09, 서브세션 server-tag-prompt) ADR-029 닉네임 자동 태그 + ADR-030 프롬프트 개선(서버). **A:** `app/nickname.py`, `config.py`(`NICKNAME_TAG_SECRET`·`_PATH`), `main.py`(lifespan에서 `app.state.tagger`), `room/ws.py`·`api/reports.py` 표시 이름 적용, 클라이언트 `net/nickname.ts`(`stripTag`·`nicknameError`)·`ui/joinModal.ts`·`ui/reportModal.ts`. 테스트 `tests/test_nickname.py` 8개(결정성·`#` 거부·재접속 동일 태그·비밀값 파일 생성·재사용 등), 클라 `nickname.test.ts` 3개 추가. **B:** `harness/providers/vllm.py` 프롬프트·few-shot, 프로브 `props_exclude` 키·샘플 5개. 결과: `pytest` 204 통과·`ruff` 무경고, client typecheck·test(28) 통과. 프로브 전후(같은 26개 샘플, vLLM `weather-harness`):

     | 지표 | 수정 전 | 수정 후 |
     |---|---|---|
     | 성공률 / 폴백률 / 원시 스키마 유효율 | 100% / 0% / 100% | 100% / 0% / 100% |
     | 기대치 일치율 | 80% (25개 판정) | 100% (25개 판정) |
     | 지연 p50 / p95 / max | 2266 / 2564 / 2602ms | 2009 / 2191 / 2295ms |

     개선: #11 미세먼지(`CHILLY_WIND`·마스크 없음 → `MILD_OK`+`MASK_OR_TISSUE`), #19·#26 욕설 `safety_flag` 검출, #20 "더워" `MILD_OK` → `HUMID_STUFFY`, 소나기에서 장갑·코트 제거, 영하에서 마스크 제거, 황사 신규 샘플 통과. 악화 없음. 남은 노이즈: 일부 추위 제보에 근거 없는 장갑·머플러(#13·#16).
7. [x] 날씨 소품 6종·받침을 Tiny Town 화풍 자체 제작 도트로 교체(2026-12-09, 서브세션): 사용자가 내려받은 Kenney 팩(Tiny Dungeon·Ski·City·Farm·Battle, RPG Urban, 1-Bit)을 번호 시트로 훑었으나 우산·목도리·외투 등 날씨 소품이 없어(1-Bit에 장갑 비슷한 손 아이콘만 있으나 단색풍) 복사하지 않고 `tools/build_props_tinytown.py`(ASCII 도트→PNG, 팔레트만 Tiny Town)로 새로 그림. 우산(파랑)·목도리(빨강 줄무늬)·장갑(주황+파랑 단)·얇은 겉옷(초록)·두꺼운 외투(청회색+흰 털)·마스크(흰 주름)·그루터기 받침. `gen_placeholder_assets.py`는 `--props` 없이는 덮어쓰지 않음. client build·typecheck·test(28) 통과, 확대 미리보기 확인(소품이 켜진 실제 광장 화면은 제보가 필요해 미확인). 남은 것: 캐릭터 16x32 교체, 이후 유료 제작 에셋(ADR-012)
   - 소품 6종이 켜진 광장 로컬 데모(2026-12-09): `tools/demo_server.py`(포트 8081, fake Redis·mock·임시 SQLite, 실서비스 8080·launchd 무관)를 `cd server && uv run python ../tools/demo_server.py`로 띄우고 `python3 tools/demo_server.py --seed`로 제보 5건 주입(활성 소품 6종 확인), 클라이언트는 `WC_DEV_BACKEND=127.0.0.1:8081 npm --prefix client run dev -- --port 5174`(`vite.config.ts`가 `WC_DEV_BACKEND` 환경변수로 프록시 대상을 바꿈, 기본 8080). 내장 브라우저에서 거치대 6곳 소품·현황판 아이콘 확인.
   - 광장 바닥·나무 배경 다듬기(2026-12-09): 바닥을 자체 제작 포장석(`tools/build_cc0_tiles.py`의 `make_paving`)으로, 나무·표지판 타일을 투명 배경으로 바꾸고 맵에 `decor` 레이어(맨 끝, `gen_placeholder_assets.py`가 생성)를 추가해 바닥·잔디 위에 겹침(`PlazaScene`이 depth 1로 그림, `manifest.ts` `MAP.layers.decor`, `assets.test.ts` 레이어 목록 갱신). 충돌 레이어·오브젝트 JSON은 이전과 동일함을 비교 확인. 검증: client build·typecheck·test(28), `uv run pytest` 204 통과, 데모(5174)에서 돌바닥 위 초록 네모·표지판 돌 네모가 사라진 것을 확인.

## 이슈 / 메모

- Mac mini는 다른 업무 프로그램과 메모리를 나눠 쓰므로 경량 스택 및 OrbStack 메모리 상한 관리 필요

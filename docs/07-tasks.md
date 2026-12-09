# 07. 프로토타입 뼈대 태스크 명세 (서브세션 위임용)

> **역사 기록:** 초기 뼈대 T1~T8 명세다(모두 완료). 이후 작업(T9~)의 명세·결과는 `03-progress.md`와 `04-decisions.md`를 본다.

> 작성: 메인 세션(Opus), 2026-12-08 (같은 날 1차 검토 반영). 근거 문서: `docs/02-architecture.md` §3~5, `docs/04-decisions.md` ADR-005~019, `docs/06-assets-2d.md`.
> 각 태스크는 Sonnet 서브세션 1개가 맡는다. 종료 전에는 CLAUDE.md §3 체크리스트(03-progress 기록, 설계 변경 시 02/04 반영, **[완료 항목 / 변경 파일 / 검증 결과 / 남은 이슈]** 보고)를 반드시 지킨다.

## 공통 규칙

- 통신 규격·설정값·디렉터리·맵 규칙은 `02-architecture.md` §3~5를 **그대로** 따른다. 바꿔야 하면 구현 전에 메인 세션에 보고한다(임의 변경 금지).
- **파일 소유권:** 각 태스크는 자기 "대상" 파일만 만든다/고친다. `server/app/main.py`는 T1이 만들고, 이후 라우터·의존 객체 연결은 **T4(REST·하네스·저장소)와 T5(WebSocket·주기 작업)만** 수정한다. T2·T3는 `main.py`를 건드리지 않는다(병렬 작업 충돌 방지).
- 외부 파일 다운로드 금지. 임시 에셋은 T6의 생성 스크립트로만 만든다(실제 CC0 에셋 선정·다운로드는 사용자가 직접 한다).
- Redis 서버를 띄우지 않아도 모든 테스트가 통과해야 한다(`fakeredis`). vLLM이 없어도 `mock` 제공자로 전체 흐름이 동작해야 한다.
- 시간에 의존하는 로직(집계 윈도우, 이동·채팅 간격)은 `now`(epoch 초 또는 ms)를 인자/주입 가능한 시계로 받아 테스트에서 고정한다.
- 무거운 의존성 금지. 허용 목록 밖의 패키지가 필요하면 메인 세션에 먼저 묻는다.
  - server: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `httpx`, `redis`, (dev) `pytest`, `pytest-asyncio`, `fakeredis`, `ruff`
  - client: `phaser`(3.x 최신), `vite`, `typescript`, (dev) `vitest`
- SQLite는 표준 라이브러리 `sqlite3` + `asyncio.to_thread`를 쓴다(ORM 없음).
- git 커밋은 하지 않는다(저장소 초기화·커밋은 메인 세션이 사용자 확인 후 진행).

## 순서와 병렬 가능 여부

```
T1 서버 기반 ──┬─ T2 하네스 ───┐
               └─ T3 저장·집계 ┴─ T4 제보·현황판 API ── T5 방 WebSocket ─┐
T6 클라이언트 기반(+ 맵/플레이스홀더) ───────────────── T7 광장 씬·UI ───┴─ T8 통합 점검
```
- 동시 진행 가능: **T1 ∥ T6**, 그다음 **T2 ∥ T3**. T6 계열(T6→T7)은 서버 계열과 파일이 겹치지 않아 언제든 병렬 가능.
- T4 → T5는 둘 다 `main.py`를 수정하므로 순차 진행.
- T5의 테스트는 자체 소형 맵 픽스처를 쓰므로 T6 완료를 기다리지 않는다. T7의 실제 동작 확인에는 T5가 필요하다.

---

## T1. 서버 기반 스캐폴딩

- **대상:** `server/pyproject.toml`, `server/app/__init__.py`, `server/app/{main.py,config.py}`, `server/app/api/health.py`, `server/app/room/broadcaster.py`, `server/tests/{conftest.py,test_health.py}`, `infra/redis.conf`, `server/.env.example`, 루트 `.gitignore`, 루트 `README.md`(실행 방법만)
- **내용:**
  - `uv init` 기반, Python 3.12, 허용 의존성 설치. `pyproject.toml`에 pytest 설정(`asyncio_mode = "auto"`, 마커 `vllm` 등록 및 기본 제외 `-m "not vllm"`)과 ruff 설정.
  - `config.py`: `02-architecture.md` §5.4 설정값 전부(`WC_` 접두사, `server/.env` 로드). `SQLITE_PATH`·`MAP_PATH` 상대 경로는 `server/` 디렉터리 기준 절대 경로로 변환. `LLM_PROVIDER=vllm`이고 `VLLM_MODEL`이 비면 검증 오류.
  - `room/broadcaster.py`: `RoomBroadcaster` Protocol(`async def broadcast(message: dict) -> None`)과 `NullBroadcaster`(no-op). T4는 이 인터페이스로 `report_added`를 보내고, T5가 실제 구현을 연결한다.
  - `main.py`: `create_app(settings: Settings | None = None)` 팩토리, lifespan, `app.state`에 의존 객체를 담는 자리(현재는 `NullBroadcaster`만). `/api/health` 라우터 등록.
  - `GET /api/health` (§5.2): `llm_provider`는 설정값 그대로.
  - `infra/redis.conf`: `bind 127.0.0.1`, `port 6379`, `protected-mode yes`, `maxmemory 64mb`, `maxmemory-policy allkeys-lru`, `save ""`, `appendonly no`.
  - `.gitignore`: `.venv/`, `server/data/`, `.env`, `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`.
  - `.env.example`: §5.4의 모든 키와 기본값(실제 Tailscale IP는 넣지 않음).
- **검증:** `cd server && uv run pytest` 통과, `uv run ruff check .` 무경고, `uv run uvicorn app.main:app --port 8080` 기동 후 `curl localhost:8080/api/health`가 200·`{"status":"ok","llm_provider":"mock"}`.

## T2. vLLM 하네스 (스키마·제공자·파이프라인)

- **선행:** T1
- **대상:** `server/app/harness/{__init__.py,weather_report.schema.json,schema.py,preprocess.py,pipeline.py}`, `server/app/harness/providers/{__init__.py,base.py,mock.py,vllm.py}`, `server/tests/harness/`
- **내용:**
  - `weather_report.schema.json`: `02-architecture.md` §3 JSON을 **글자 그대로** 복사한 정본. vLLM에는 이 파일 내용을 보낸다.
  - `schema.py`: `WeatherReportHarnessOutput` Pydantic 모델(`extra="forbid"`, enum은 `Literal` 또는 `StrEnum`), `fallback_output()`(§3 폴백 고정값).
  - `preprocess.py`: `normalize(text, max_len) -> str` — 앞뒤·연속 공백 정리, `max_len`자로 자르기. `mask_pii(text) -> str` — 휴대폰/유선 전화번호(하이픈·공백·점 구분 포함), 상세 주소(`101동 1203호`, `12-3번지`, `○○로 12길 34` 등) 패턴을 `***`로 마스킹. 본문과 위치 힌트 모두에 적용.
  - `providers/base.py`: `LLMHarnessProvider` Protocol — `async def generate(text: str, location_hint: str) -> dict`.
  - `providers/mock.py`: `MockLLMProvider` — 결정적 규칙으로 스키마에 맞는 dict 반환(같은 입력 → 같은 출력). 최소 규칙: "비/우산/소나기"→`SUDDEN_RAIN`+`UMBRELLA`+`UNEXPECTED_PRECIPITATION_OR_WIND`, "칼바람/바람"→`CHILLY_WIND`+`MUFFLER`, "춥/얼어"→`BITING_COLD`+`GLOVES`,`HEAVY_COAT`+`COLDER_THAN_FORECAST`, "눈/미끄"→`SNOW_SLIPPERY`, "습/덥/후덥"→`HUMID_STUFFY`+`WARMER_OR_HUMIDER_THAN_FORECAST`, 그 외 `MILD_OK`+`MATCHES_FORECAST`+`NONE`. 키워드는 입력에서 매칭된 단어(최대 4개, 각 10자 이하). `summary_line`·`board_callout`은 "~해요/~중" 톤의 고정 문구.
  - `providers/vllm.py`: `httpx.AsyncClient`로 `POST {VLLM_BASE_URL}/chat/completions`, body `{"model": VLLM_MODEL, "messages": [...], "temperature": 0.2, "max_tokens": 400, "response_format": {"type": "json_schema", "json_schema": {"name": "WeatherReportHarnessOutput", "schema": <정본 스키마>}}}`. 시스템 프롬프트: 강남구 체감날씨 제보 정리 역할, enum 의미 설명, `docs/05-design-policy.md` §2 말투, 개인정보·비속어 비노출, 날씨와 무관하거나 유해한 입력은 `safety_flag=true`. 타임아웃 `VLLM_TIMEOUT_SECONDS`. 응답 `choices[0].message.content`를 JSON 파싱해 반환.
  - `pipeline.py`: `async def run_harness(text, location_hint, provider) -> HarnessResult(output, is_fallback, masked_text, masked_location)` — 전처리 → 제공자 → `02-architecture.md` §3 **후처리 보정** → Pydantic 검증 → 실패/타임아웃/예외 시 폴백(예외는 로그만 남기고 삼킴).
  - `providers/__init__.py`: `build_provider(settings)` 팩토리(`mock`|`vllm`).
- **검증:**
  - 정본 스키마 ↔ Pydantic 일치: 정본의 `required`·각 필드 `enum`·`maxLength`·`minItems`/`maxItems`를 읽어 Pydantic 모델 필드 정의와 비교하는 테스트, 그리고 경계값 샘플(유효/무효 각 5개 이상)이 양쪽에서 같은 판정을 받는지 테스트.
  - 마스킹 테스트(전화번호 3형식, 주소 3형식), mock 결정성·스키마 적합성 테스트.
  - vLLM 제공자: `httpx.MockTransport`로 정상 / JSON 아님 / 스키마 위반 / 타임아웃 / 5xx → 정상 외에는 폴백. 후처리 보정(길이 초과 자르기, `NONE` 혼합 제거, region 강제) 테스트.
  - 실제 vLLM 호출 테스트는 `@pytest.mark.vllm`(기본 실행 제외).

## T3. 저장소·집계·쿨다운·금칙어

- **선행:** T1
- **대상:** `server/app/store/{__init__.py,sqlite_repo.py,realtime.py}`, `server/app/aggregator.py`, `server/app/moderation/{__init__.py,filter.py,banned_words.txt}`, `server/tests/store/`, `server/tests/moderation/`
- **내용:**
  - `sqlite_repo.py`: 테이블 `reports(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, nickname TEXT, location_hint_masked TEXT, text_masked TEXT, result_json TEXT, weather_mood TEXT, is_fallback INTEGER, safety_flag INTEGER, created_at INTEGER /*epoch 초 UTC*/)` + `created_at` 인덱스. **원문은 저장하지 않고 마스킹된 텍스트만** 저장. 시작 시 `CREATE TABLE IF NOT EXISTS`, 상위 폴더 생성. 메서드: `insert_report(...) -> id`, `recent_reports(limit) -> list`(폴백·`safety_flag` 제외, 시간 제한 없음, ADR-020).
  - `realtime.py`: `RealtimeStore` Protocol + `RedisRealtimeStore`(`redis.asyncio`, `decode_responses=True`, 키 접두사 `wc:`). `build_realtime_store(settings)`는 `USE_FAKE_REDIS=true`면 `fakeredis.aioredis.FakeRedis`를 쓴다(fakeredis는 dev 의존성이므로 import는 그 분기 안에서만).
    - 쿨다운: `try_acquire_cooldown(session_id) -> (ok, retry_after)` — `SET wc:cooldown:{sid} 1 NX EX {REPORT_COOLDOWN_SECONDS}`, 실패 시 `TTL` 반환 (ADR-019).
    - 소품: `record_props(session_id, props, now)` — 소품별 `ZADD wc:prop:{PROP} {now} {sid}`(같은 세션은 score만 갱신 → 고유 제보자 수 = 윈도우 정리 후 `ZCARD`). `NONE` 제외 (ADR-009).
    - 키워드: `record_keywords(report_id, keywords, now)` — `ZADD wc:kw:events {now} {report_id}:{keyword}`.
    - 무드: `record_mood(report_id, mood, now)` — `ZADD wc:mood:events {now} {report_id}:{mood}`.
    - 조회 전에 `ZREMRANGEBYSCORE key -inf {now - window}`로 정리. 모든 키에 `EXPIRE`(윈도우 + 여유)로 고아 키 방지.
  - `aggregator.py`: `async def build_board_snapshot(store, repo, settings, now) -> BoardSnapshot`(Pydantic 모델도 여기 정의) — `02-architecture.md` §5.2의 집계·정렬·동률 규칙 그대로.
  - `moderation/filter.py`: `is_allowed(text) -> bool` — 소문자화·공백/특수문자 제거 후 금칙어 부분 일치, URL·연락처 유도 패턴(`http`, `www.`, `.com`, `카톡`, `오픈채팅` 등) 차단. `banned_words.txt`는 한 줄 한 단어, `#` 주석 허용, 기본 욕설·광고어 20개 내외(외부 목록 복사 금지, 직접 작성).
- **검증(고정 시각 주입):** ① 같은 세션 3회 → 소품 비활성(고유 1명), ② 서로 다른 2세션 → 활성, ③ 61분 경과 → 해제, ④ 쿨다운 두 번째 시도 거부 + `retry_after > 0`, ⑤ 키워드 top 8 정렬·동률, ⑥ `dominant_mood` `UNCLEAR` 제외·없을 때 `UNCLEAR`, ⑥-1 61분 지난 제보도 `recent_reports`에는 남음(ADR-020), ⑦ 금칙어·URL 차단과 정상 날씨 문장 통과(오탐 사례 3개 이상: "바람이 쎄요", "시발점"처럼 걸리면 안 되는 예를 포함해 판단 근거를 테스트로 남김).

## T4. 제보·현황판 REST API (+ 서버 의존 객체 조립)

- **선행:** T2, T3
- **대상:** `server/app/api/{reports.py,board.py}`, `server/app/main.py`(수정), `server/tests/api/`
- **내용:**
  - `main.py` lifespan에서 settings → SQLite repo, RealtimeStore, LLM provider, `NullBroadcaster`를 만들어 `app.state`에 넣고 종료 시 정리. 테스트는 `create_app(settings)`로 `USE_FAKE_REDIS=true`, 임시 SQLite 경로 주입.
  - `POST /api/reports`, `GET /api/board`: `02-architecture.md` §5.2의 요청·응답·**처리 순서** 그대로. `X-Session-Id` 누락·UUID 아님 → 422.
  - `report_added`는 `app.state.broadcaster.broadcast(...)`로 보낸다(폴백·`safety_flag` 제보는 보내지 않음).
- **검증:** `TestClient` + mock + fakeredis: 201 응답 형식, 같은 세션 재요청 429·`retry_after_seconds`, 422(금칙어·길이·세션 헤더), 422 후 쿨다운 미소모, 두 세션 "비가 갑자기 와요" → `GET /api/board`의 `active_props == ["UMBRELLA"]`, 폴백을 강제하는 가짜 제공자 → 201·`is_fallback=true`·보드 미반영, 가짜 broadcaster로 `report_added` 호출 여부.

## T5. 방 WebSocket (입장·이동·채팅·관람)

- **선행:** T4 (같은 `main.py` 수정), T3(금칙어·집계)
- **대상:** `server/app/room/{tilemap.py,manager.py,ws.py}`, `server/app/main.py`(수정), `server/tests/room/`(5x5 정도 소형 Tiled 맵 픽스처 포함)
- **내용:**
  - `tilemap.py`: Tiled JSON 로드(`02-architecture.md` §4.1 규칙), `is_walkable(x, y)`, `spawn_points()`, `board_tile()`, `prop_stands() -> dict[prop, (x,y)]`. 규칙 위반 맵은 시작 시 명확한 오류.
  - `manager.py`: 인메모리 방 상태(단일 프로세스 MVP). players(최대 `ROOM_CAPACITY`), spectators(최대 `SPECTATOR_CAPACITY`), 세션별 위치·방향·마지막 이동/채팅 시각·연결 객체. `RoomBroadcaster` 구현(모든 연결에 전송, 실패한 연결은 정리). 다중 워커 확장 시 Redis Pub/Sub로 교체할 수 있게 전송 경로는 한 메서드로 모은다. 상태 변경은 `asyncio.Lock`으로 보호.
  - `ws.py`: §5.3의 모든 메시지·규칙·오류 코드. 스폰은 비어 있는 `spawn` 중 무작위(테스트용 시드 주입 가능), 모두 차 있으면 가장 가까운 통과 가능 타일. 연결 종료 시 정리 + `player_left`·`capacity` 브로드캐스트.
  - `main.py`: `NullBroadcaster`를 room manager로 교체, `/ws/room` 등록, lifespan에 `BOARD_REFRESH_SECONDS` 주기 작업(보드 재계산 → 변경 시 `board_updated`) 추가·종료 시 취소.
- **검증:** `TestClient.websocket_connect` 다중 연결(정원 2로 설정): `welcome` 형식, 입장/퇴장 브로드캐스트, 3번째 연결은 관람자, 관람자 `move`/`chat` 거부, player 퇴장 후 `capacity.seat_available=true` → `promote` 성공(`promoted` + 다른 연결에 `player_joined`), 정원 찬 상태의 `promote_rejected full`, 벽·2칸·맵 밖 이동 → `move_rejected`, 100ms 미만 연속 이동 거부(주입 시계), 금칙어 채팅 `chat_rejected banned`, 같은 세션 재접속 시 이전 연결 `error replaced`, `join` 전 메시지 `join_required`, 잘못된 JSON `invalid_message`, REST 제보 후 WS로 `report_added` 수신.

## T6. 클라이언트 기반 + 맵·플레이스홀더 에셋

- **선행:** 없음 (T1과 병렬)
- **대상:** `client/` 골격(`package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`), `client/src/{main.ts,assets/manifest.ts,protocol/*.ts,net/*.ts}`, `tools/gen_placeholder_assets.py`, `client/public/assets/**`, `client/src/**/*.test.ts`
- **내용:**
  - Vite + TS(strict) + Phaser 3. Phaser 설정은 `02-architecture.md` §4.2(480x320, `zoom: 2`, `pixelArt`, `roundPixels`, `scale.mode NONE`). 이 태스크에서는 빈 `BootScene`이 매니페스트 에셋을 로드하고 맵을 그리기만 한다.
  - `vite.config.ts`: 개발 서버에서 `/api` → `http://127.0.0.1:8080`, `/ws` → `ws://127.0.0.1:8080`(`ws: true`) 프록시.
  - `manifest.ts`: 에셋 키·경로·프레임 크기 단일 정의 — 타일셋 16x16, 캐릭터 시트 16x32(`06-assets-2d.md` §1 시트 배치 규칙), 소품 16x16, `gear_props` ↔ `props/*.png` 매핑(`06-assets-2d.md` §2와 동일). 게임 코드에서는 경로 문자열을 직접 쓰지 않는다.
  - `protocol/`: `02-architecture.md` §5.2~5.3의 모든 메시지·`BoardSnapshot`·`WeatherReportHarnessOutput`을 TS 타입으로(서버→클라이언트, 클라이언트→서버 각각 `type` 구별 유니온). 
  - `net/ws.ts`: 연결·자동 재접속(지수 백오프, 최대 5회)·`join` 자동 전송·타입별 핸들러 등록. `net/api.ts`: `postReport`, `getBoard`(`X-Session-Id` 자동 첨부). `net/session.ts`: `sessionStorage` 기반 `session_id`.
  - `tools/gen_placeholder_assets.py`: Python 표준 라이브러리만(zlib+struct로 PNG 작성), 출력은 결정적(같은 입력 → 같은 바이트).
    - `tiles/placeholder_tiles.png`: 16x16 타일 여러 개(바닥, 보도블록, 벽, 화단, 게시판)
    - `characters/placeholder_character.png`: 16x32 프레임, 4행(하·좌·우·상) x 3열(대기·걷기1·걷기2) = 48x128
    - `props/{umbrella,muffler,gloves,light_jacket,heavy_coat,mask_tissue}.png`: 16x16 투명 배경, 소품별 다른 색·간단한 모양
    - `maps/gangnam_plaza.json`: 30x20, §4.1 레이어·오브젝트 규칙(테두리 벽, 중앙 광장, 게시판 1, 소품 거치대 6(`name`=소품 값), 스폰 8)
  - `package.json` 스크립트: `dev`, `build`, `typecheck`(`tsc --noEmit`), `test`(vitest), `assets`(`python3 ../tools/gen_placeholder_assets.py`).
- **검증:** `npm run typecheck`·`npm run build`·`npm test` 통과. 생성 스크립트 2회 실행 결과가 동일한지(해시 비교), PNG 크기·맵 레이어/오브젝트 개수 검증 테스트. `npm run dev`로 띄운 화면에 맵이 2배 정수 배율로 선명하게 보이는지(스크린샷으로 확인).

## T7. 광장 씬 + DOM UI

- **선행:** T6. 실제 동작 확인은 T5 서버와 함께.
- **대상:** `client/src/scenes/{BootScene.ts,PlazaScene.ts}`, `client/src/ui/*.ts`, `client/src/game/*.ts`(경로 탐색 등 순수 로직), `client/index.html`, `client/src/style.css`
- **내용:**
  - 입장 모달: 닉네임 입력 → WS 연결·`join`. `welcome.you.role`에 따라 player/관람 모드. `error invalid_nickname`이면 모달에 안내.
  - 이동: 방향키 1회 = 1타일 `move`(누르고 있으면 120ms 간격 반복). 로컬 캐릭터는 낙관적으로 120ms 트윈 이동, `move_rejected`면 서버 위치로 즉시 복귀. 클릭 이동은 클라이언트 BFS(맵 `collision` 기준, 순수 함수로 `game/pathfind.ts`) → 타일 하나씩 120ms 간격 전송, 새 클릭이나 거부 시 경로 취소. 다른 플레이어는 `player_moved`를 120ms 트윈으로 보간, `dir`별 걷기 애니메이션. 캐릭터 `depth = y`.
  - 말풍선: 머리 위 텍스트(최대 40자, 줄바꿈), 4초 후 사라짐, 같은 캐릭터의 새 말풍선은 이전 것을 대체. 채팅 입력줄은 player만 활성, `chat_rejected` 사유를 짧게 안내.
  - 제보: 게시판 타일에 인접한 상태에서 스페이스, 게시판 클릭, 또는 '제보하기' 버튼 → DOM 모달(위치 힌트 30자 + 본문 120자, 글자 수 표시) → `POST /api/reports`. 결과 카드(`summary_line`, `board_callout`)를 잠시 표시, `is_fallback`이면 "정리하지 못했어요" 안내, 429면 남은 시간 카운트다운. 관람자도 가능. 모달이 열려 있으면 게임 키 입력을 막는다.
  - 현황판 패널(DOM, 우측 320px): `dominant_mood`, `top_keywords`, `active_props` 배지(소품 PNG를 CSS `image-rendering: pixelated`로 2배 이상 확대), `recent_reports`(`created_at`은 "5분 전"처럼 상대 시간, ADR-020). `welcome`·`report_added`·`board_updated`로 갱신.
  - 소품: `active_props`의 소품을 맵 `prop_stand`(name 일치) 위치에 표시/숨김.
  - 관람 모드: 상단 배너 "정원이 가득 찼어요 (n/20) — 지켜보는 중", `capacity.seat_available`이면 '입장하기' 버튼 → `promote`, `promote_rejected`면 안내.
  - 한글 텍스트는 시스템 산세리프(픽셀 폰트는 미결).
- **검증:** `npm run typecheck`·`npm test`(경로 탐색 단위 테스트 포함) 통과. T5 서버와 함께 T8 시나리오 ①~⑤를 브라우저로 직접 확인하고 스크린샷을 남긴다.

## T8. 통합 점검 (메인 세션 주관)

- 서버(`WC_LLM_PROVIDER=mock`, `WC_USE_FAKE_REDIS=true`, 이후 Homebrew Redis로 1회 더) + 클라이언트 개발 서버 실행.
- 시나리오: ① 3탭 입장·이동 동기화(방향키·클릭), ② 말풍선 표시와 금칙어 거부, ③ `WC_ROOM_CAPACITY=2`로 3번째 탭 관람 모드 → 1명 퇴장 후 '입장하기', ④ 서로 다른 2탭에서 "비가 갑자기 와요" 제보 → 우산 소품 활성 + 현황판 갱신(1탭 제보만으로는 비활성), ⑤ 같은 탭 재제보 → 쿨다운 카운트다운, ⑥ 새로고침 시 같은 세션으로 재입장.
- 결과를 `03-progress.md`에 기록하고 코드 리뷰(`ecc:fastapi-reviewer`, `ecc:typescript-reviewer`).

## 미결 사항 (구현 중 필요해지면 메인 세션이 사용자에게 1개씩 질문)

- 닉네임 중복 허용 여부(잠정: 허용, 표시만 함).
- vLLM 서빙 모델 선정(`VLLM_MODEL`) — 인프라 Step 1에서 결정.
- 한글 픽셀 폰트 사용 여부.
- 실제 CC0 에셋 세트 선정(사용자 직접 다운로드).

# 02. 시스템 아키텍처 및 데이터 규격

## 1. 전체 구성도

- **Frontend (2D Web Client):** 브라우저 기반 2D 캔버스(Phaser 3, ADR-006; Vite + TypeScript, 바닐라 DOM UI, ADR-015) + 제보 입력창 + 강남구 날씨 현황판 오버레이
- **Backend (M4 Mac mini):**
  - REST API: 제보 접수, vLLM 하네스 호출, 현황판 데이터 조회
  - WebSocket: 강남구 단일 방(Room) 캐릭터 위치, 입장/퇴장, 말풍선, 소품 상태 브로드캐스트
  - Storage: SQLite(제보·하네스 로그) + Redis(60분 키워드/소품 카운터, 방 상태) — ADR-010
- **Inference Node (Windows 11 + RTX 4060 Ti 8GB):**
  - vLLM OpenAI 호환 서버 (`http://<TAILSCALE_IP>:8000/v1/chat/completions`)
  - 4비트 양자화 경량 한국어/다국어 LLM 사용

## 2. vLLM 하네스 파이프라인

1. **전처리(Pre-process):** 입력 길이 제한(예: 120자), 공백 정리, 개인정보(전화번호·상세 주소) 패턴 마스킹
2. **추론(Structured Output):** `response_format`에 아래 JSON Schema를 전달해 형식 강제
3. **검증 및 폴백(Post-process):** 스키마 및 `enum` 유효성 검증, 타임아웃/오류 시 안전한 기본 카드(`UNCLEAR`) 반환
4. **컨텍스트 집계(Aggregator):**
   - 최근 60분 내 강남구 제보의 `keywords` 빈도 집계
   - 최근 60분 내 동일 `gear_props`를 서로 다른 세션 2명 이상이 제보하면(ADR-009) 방의 활성 소품 목록에 반영

## 3. vLLM 출력 JSON 스키마 (`WeatherReportHarnessOutput`)

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "region_code",
    "region_label",
    "weather_mood",
    "forecast_gap",
    "summary_line",
    "keywords",
    "gear_props",
    "board_callout",
    "safety_flag"
  ],
  "properties": {
    "region_code": { "type": "string", "enum": ["SEOUL_GANGNAM"] },
    "region_label": { "type": "string", "maxLength": 20 },
    "weather_mood": {
      "type": "string",
      "enum": [
        "BITING_COLD",
        "CHILLY_WIND",
        "MILD_OK",
        "HOT",
        "HUMID_STUFFY",
        "SUDDEN_RAIN",
        "HEAVY_RAIN_WIND",
        "SNOW_SLIPPERY",
        "UNCLEAR"
      ]
    },
    "forecast_gap": {
      "type": "string",
      "enum": [
        "MUCH_COLDER_THAN_FORECAST",
        "COLDER_THAN_FORECAST",
        "MATCHES_FORECAST",
        "WARMER_OR_HUMIDER_THAN_FORECAST",
        "UNEXPECTED_PRECIPITATION_OR_WIND"
      ]
    },
    "summary_line": { "type": "string", "maxLength": 45 },
    "keywords": {
      "type": "array",
      "minItems": 1,
      "maxItems": 4,
      "items": { "type": "string", "maxLength": 10 }
    },
    "gear_props": {
      "type": "array",
      "maxItems": 3,
      "items": {
        "type": "string",
        "enum": [
          "NONE",
          "UMBRELLA",
          "MUFFLER",
          "GLOVES",
          "LIGHT_JACKET",
          "HEAVY_COAT",
          "MASK_OR_TISSUE"
        ]
      }
    },
    "board_callout": { "type": "string", "maxLength": 24 },
    "safety_flag": { "type": "boolean" }
  }
}
```

- **정본(canonical) 스키마 파일:** 위 JSON을 `server/app/harness/weather_report.schema.json`에 그대로 두고, vLLM `response_format`에는 이 파일을 그대로 전달한다. Pydantic 모델은 응답 검증용이며, 둘의 일치는 테스트로 확인한다(Pydantic이 생성하는 `$defs`/`title`이 붙은 스키마를 vLLM에 보내지 않는다).
- **폴백 카드(`UNCLEAR`)** 고정값: `region_label="강남구"`, `weather_mood="UNCLEAR"`, `forecast_gap="MATCHES_FORECAST"`, `summary_line="제보를 정리하지 못했어요"`, `keywords=["확인중"]`, `gear_props=[]`, `board_callout=""`, `safety_flag=false`. 폴백 제보는 SQLite에만 저장하고 **집계·현황판·`report_added` 브로드캐스트에서 제외**한다.
- **후처리 보정:** `region_code="SEOUL_GANGNAM"`, `region_label="강남구"`로 강제. 길이 초과 문자열은 최대 길이로 자르고, `keywords`의 빈 문자열·중복은 제거(결과가 0개면 폴백). `gear_props`에 `NONE`이 다른 값과 섞이면 `NONE` 제거, 중복 제거. 보정 후에도 Pydantic 검증 실패 시 폴백.
- **제보 일관성 보정 (ADR-063, `harness/consistency.py`):** 원문에 뚜렷한 더위 표현(더워·덥·더운·쪄·찜통·땀. '더워지'·'안 더워'·'덥지 않' 제외)만 있는데 분위기가 BITING_COLD/CHILLY_WIND/MILD_OK/UNCLEAR면 HOT(습함 표현이 있으면 HUMID_STUFFY)로, `forecast_gap`이 COLDER 계열이면 MATCHES_FORECAST로 되돌린다. 뚜렷한 추위 표현(추워·춥·추운·시려·얼어)만 있는데 HOT/HUMID_STUFFY면 BITING_COLD로. 더위·추위가 함께 있거나 `safety_flag=true`면 손대지 않는다. `summary_line`·`board_callout`·`keywords`가 반대 의미면 분위기별 기본 문구로 교체. 보정하면 INFO 로그 한 줄. 추가로 근거 없는 분위기를 걷어 낸다(`_ground`): 더위 어휘가 전혀 없는 HOT/HUMID_STUFFY는 UNCLEAR(비 얘기면 SUDDEN_RAIN), '안 더워요'처럼 부정뿐이면 MILD_OK, '습하다' 말 없는 더위는 HOT, 원문에 없는 '습함' 키워드는 제거.
- **`weather_mood` HOT(더워요):** 그냥 덥다/더워/쪄/땀 → HOT, 습하다·끈적·후덥지근 → HUMID_STUFFY. 광장 날씨 연출은 맑음 취급(효과 없음). 제보자 체감이 최우선이며, 실황은 모델에 주지 않고 `forecast_gap`만 서버가 계산한다(ADR-064).

## 4. 저장소 디렉터리 구조 (프로토타입)

```
weather-chat/
├─ server/                 # FastAPI (uv, ADR-005·017)
│  ├─ pyproject.toml / uv.lock
│  ├─ app/
│  │  ├─ main.py           # create_app(), 라우터 등록, lifespan(의존 객체 조립)
│  │  ├─ config.py         # pydantic-settings (§5.4)
│  │  ├─ static.py         # 빌드된 client/dist 를 `/` 에 마운트 + 캐시 헤더 (API·WS 라우트가 우선). `/about`·`/about/` → `about.html`(no-cache, ADR-039)
│  │  ├─ harness/          # weather_report.schema.json, schema.py, preprocess.py, providers/{base,mock,vllm}.py, pipeline.py
│  │  ├─ store/            # sqlite_repo.py, realtime.py(RealtimeStore 인터페이스 + Redis 구현)
│  │  ├─ aggregator.py     # 키워드·소품·무드 60분 집계 (ADR-009)
│  │  ├─ moderation/       # banned_words.txt, filter.py
│  │  ├─ room/             # broadcaster.py(인터페이스), manager.py, tilemap.py, ws.py
│  │  └─ api/              # health.py, reports.py, board.py
│  └─ tests/
├─ client/                 # Vite + TypeScript + Phaser 3 (ADR-006·015)
│  ├─ index.html, vite.config.ts, tsconfig.json, package.json
│  ├─ public/assets/       # tiles/ characters/(character_0..7.png, 색 변형은 닉네임 태그로 결정: game/characterVariant.ts) props/ ui/ maps/ (docs/06-assets-2d.md)
│  └─ src/
│     ├─ main.ts           # Phaser 설정 (§4.2)
│     ├─ assets/manifest.ts# 에셋 키 ↔ 경로·프레임 규격 단일 관리 (ADR-012)
│     ├─ protocol/         # REST·WS 메시지 타입 (§5와 1:1)
│     ├─ net/              # ws client, api client
│     ├─ scenes/           # BootScene, PlazaScene
│     └─ ui/               # 바닐라 DOM 오버레이 (입장, 제보, 현황판, 관람 배너)
├─ tools/gen_placeholder_assets.py  # 임시 플레이스홀더 맵·거치대 받침 생성 (표준 라이브러리만, 외부 다운로드 없음)
├─ tools/build_character_tinytown.py # 캐릭터 시트 8종(character_0..7.png) 자체 제작 도트 생성 (ADR-035)
└─ infra/redis.conf        # ADR-011
```

### 4.1 공유 맵 파일
- 경로: `client/public/assets/maps/gangnam_plaza.json` (Tiled JSON, orthogonal, 16px, **30 x 20 타일**). 서버는 설정값 `MAP_PATH`로 같은 파일을 읽어 충돌을 검증한다(ADR-016).
- 레이어:
  - `ground`: 타일 레이어(표시용). 보도블록↔차도 경계를 코너 규칙으로 이은 Wang 바닥 타일 16종 + 횡단보도(16)·중앙선(17) 타일을 쓴다(ADR-042·046). 차도 위아래 경계 칸은 절반이 보도블록인 경계 타일이다.
  - `decor`: 타일 레이어(표시용, 맨 끝 배열). 투명 배경 타일(현황판 표지판)을 `ground` 위에 겹쳐 그린다(클라이언트 depth 1, 캐릭터·받침보다 아래). 서버는 읽지 않으며 충돌은 `collision`만 따른다. 근거: 배경이 포함된 타일은 바닥 종류가 바뀔 때마다 색 네모가 비쳐 보이기 때문(ADR-032).
  - `collision`: 타일 레이어. gid가 0이 아니면 통과 불가. 클라이언트에서는 보이지 않게 둔다.
  - `objects`: 오브젝트 레이어. 각 오브젝트는 `type` 필드로 구분하고(`spawn` 8개, `board` 1개(호환용, 그리지 않음), `prop_stand` 6개(호환용, 그리지 않음)), 좌표는 **타일 좌상단 픽셀**(16의 배수)이며 서버·클라이언트는 `x/16, y/16`으로 타일 좌표를 얻는다. `prop_stand`는 `name`에 `gear_props` 값(`UMBRELLA` 등)을 넣어 소품별 위치를 고정한다.
  - **`decor_image` 오브젝트(표시 전용, ADR-046·054~059):** 스카이라인+거리 외벽 `street_row`(30x4칸 = 480x64)·발밑 띠 `foot_strip`(30x1칸)·버스 정류장 4x2·긴 벤치 4x1·신호등·가로등·가로수·자판기 1x2·택시 승강장(택시 2x2) 등 여러 칸 그림은 `decor/{name}.png`를 별도 이미지로 로드해 `type: "decor_image"`, `name`(이미지 이름), `x/y`(그림 **왼쪽 위** 픽셀, 16의 배수), `width/height`(픽셀)로 배치한다(전체 이름·크기: `06-assets-2d.md` §1). 클라이언트는 그림 아래 가장자리 y를 depth로 써서 캐릭터(depth = 발밑 y)가 그림 앞/뒤로 지나가게 한다(가로등 뒤로 걸으면 가려짐). 예외: `foot_strip`은 depth 2(바닥), `taxi`는 `TaxiStand`가 직접 그려 움직인다(ADR-059). 충돌은 `collision` 레이어에 그림 **밑동 줄만** 칠한다(`foot_strip`은 칠하지 않음). 서버 파서(`tilemap.py`)는 `spawn/board/prop_stand` 외의 type을 무시하되, 이름이 `bench`·`bus_stop`(`SEAT_DECOR`)인 `decor_image`만 읽어 **밑동 칸**(그림 맨 아랫줄 전체, 4칸이면 4칸)을 `Tilemap.benches`로 보관한다(앉기 검증용, ADR-048·055; 테스트로 고정). `board`는 서버가 정확히 1개를 요구하지만 그림·충돌 없이 호환용으로만 남는다(ADR-055). 타일로 잘라 decor 레이어에 넣는 방식은 쓰지 않았다: 장식이 한 장의 그림이라 정렬(depth)·교체가 쉽고 타일셋에 타일이 불어나지 않는다.
  - **차량 연출(ADR-057~059, 클라이언트 전용 장식):** `game/traffic.ts`가 위 차선(13행, 서쪽 진행)·아래 차선(15행, 동쪽 진행)에 파랑·초록 버스를 번갈아 달리게 한다. 위 차선 버스는 정류장 앞(`STOP_X`)에서 4.5초 서고, 횡단보도(13~16열·12~16행)에 캐릭터가 있으면 아직 들어가지 않은 버스는 그 앞에서 기다리며 앞차와 10px 안으로 가까워지면 멈춘다. `game/taxi.ts`의 `TaxiStand`는 승강장 택시가 가끔 나가고 돌아오게 한다. 둘 다 서버·충돌과 무관하고 `prefers-reduced-motion`이면 정지한다.
- 플레이어끼리는 겹칠 수 있다(플레이어 간 충돌 없음).
- 실제 에셋으로 교체할 때는 같은 레이어·오브젝트 규칙으로 Tiled에서 맵을 다시 만든다(타일 인덱스는 에셋마다 달라지므로 맵 파일도 함께 교체).

### 4.2 화면 구성
- Phaser 게임 해상도 480x320(= 맵 30x20 x 16px), `zoom: 2` → 캔버스 960x640. `pixelArt: true`, `roundPixels: true`, `scale.mode = NONE`, `autoCenter` 미사용(정수 배율 유지, ADR-012). 카메라 스크롤 없음(맵 전체가 한 화면).
- 페이지 레이아웃: 좌측 캔버스 960x640 + 우측 DOM 현황판 패널 폭 320px, 캔버스 아래 채팅 입력줄. 모달(입장·제보)과 관람 배너는 캔버스 위 오버레이.
- **좁은 화면(뷰포트 960px 미만, ADR-034):** 내부 해상도를 정수 3배(1440x960)로 그리고(`main.ts`: 480x320 x 줌, Phaser zoom 1; `PlazaScene`: 카메라 줌 = 내부 폭/480) CSS로 폭 100%에 맞춰 줄이며 `image-rendering: auto`. 960px 이상은 줌 2(960x640, `pixelated`). 이름표·말풍선 DOM은 캔버스 표시 폭/480 배율로 위치만 맞추고 글자는 줄이지 않는다(`EntityLabels`, `game/viewScale.ts`). 모달은 `position: fixed`로 화면 전체 기준. 줌은 로드 시점의 `innerWidth`로 정한다.
- 캐릭터(16x32)는 발밑 타일 기준으로 그리고 `depth = y`로 정렬한다.

### 4.3 광장 전광판과 날씨 연출 (ADR-050·052, 클라이언트 전용·에셋 없음)
- **전광판:** 오른쪽 약국 지붕 위(월드 x370,y2, 108x36, depth 200000 — 날씨 연출보다 앞, ADR-054·064)에 `CanvasTexture`로 그린다. 5x7 숫자(2배로 확대)·8x8 아이콘(해·구름·구름많음·비·눈·체감 온도계)은 `game/billboard.ts`가 코드로 정의한 비트맵이며 외부 폰트·이미지 없음. 한 화면에 `[하늘/강수 아이콘] 기온°(노랑)  [온도계] 체감°(하늘색 #6fd8ff)`를 고정 표시한다(번갈아 바꾸지 않음, ADR-064). 체감이 반올림 기온과 같거나 없으면 기온만 가운데, `kma` 없음·`stale`·기온 null이면 `--°`. 현황판 기상청 카드의 '체감'도 같은 하늘색. 숫자 아래 글자 라벨 `기온`·`체감온도`(ADR-068·072)는 도트가 아니라 전광판 테두리 안쪽 아래 띠에 얹는 `#labels` 위 DOM 오버레이(`ui/billboardLabels.ts`, 갈무리 폰트·숫자와 같은 색, 위치는 화면 배율에 맞추고 글자는 8~11px)이며 체감이 같아 기온만 보이면 `기온`만, `--°`이면 없다. 기상청 카드도 `기온`/`체감온도` 글자를 쓴다. 전광판(사방 4px 여유)을 누르면 시간대별 예보 창(ADR-053)이 열린다.
- **결정 규칙 (`game/weather.ts`, 순수 함수):** 입력 `mood_counts`·`dominant_mood`·`kma`(stale이면 무시).

| 순서 | 조건 | 결과 |
|---|---|---|
| 1 | 날씨 제보(UNCLEAR 제외) 합계 ≥ 2, 최다 분위기 개수 ≥ 2, 최다가 아래 표의 분위기 | 그 분위기의 효과 (출처: 제보 다수) |
| 동률 | `dominant_mood`(가장 최근)가 동률 후보면 그것, 아니면 HEAVY_RAIN_WIND > SNOW_SLIPPERY > SUDDEN_RAIN > CHILLY_WIND | |
| 2 | 위가 아니면(표본 < 2건, 최다가 무난·추위·후텁 등) | 기상청 `precip`: RAIN·SHOWER·DRIZZLE → 비(`rain_mm` ≥ 10이면 굵은 비), SNOW·SNOW_FLURRY·RAIN_SNOW·DRIZZLE_SNOW → 눈. 풍속 ≥ 7m/s → 바람 (출처: 기상청) |
| 3 | 둘 다 없음 | 맑음(효과 없음) |

  제보 효과: SUDDEN_RAIN → 비, HEAVY_RAIN_WIND → 굵은 비+바람, SNOW_SLIPPERY → 눈, CHILLY_WIND → 바람(기상청 강수가 있으면 함께). 제보가 비·눈일 때 기상청 풍속 ≥ 7m/s면 바람도 더한다. 임계값: `MIN_REPORTS=2`, `WIND_MS=7`, `HEAVY_RAIN_MM=10`.
- **효과 (`game/weatherFx.ts`):** 텍스처는 Graphics로 생성(빗줄기 1x4·1x5, 눈 2x2, 잎·먼지 2~3px, 물튐 3x1), 파티클은 고정 풀(비 180·굵은 비 최대 340·눈 90·잎 6·물튐 24 — 상한)에 정수 좌표로 그린다. 비·눈·바람 레이어별 level이 약 1.2초에 걸쳐 0↔1로 움직여 페이드 전환. 화면 톤은 전체 사각형(비 파랑 α0.2, 굵은 비 0.34, 눈 0.1 밝은 파랑). 바람이 있으면 빗줄기·눈이 기울고 잎·먼지가 가끔 가로로 지나간다. depth 10만(빌딩·캐릭터 위), interactive 아님(입력 불투과). 휴대폰·좁은 화면은 개수 65%, `prefers-reduced-motion`이면 15%·물튐·잎 없이 톤만. 탭이 숨겨지면 Phaser 루프가 멈춘다.
- 현황판 '지금 분위기' 밑에 '광장 날씨: 비 (제보 다수)' 근거 한 줄(없으면 '맑음').

## 5. 통신 규격 (REST / WebSocket)

### 5.1 세션 식별
- 클라이언트는 최초 접속 시 `crypto.randomUUID()`로 `session_id`를 만들어 `sessionStorage`에 보관하고 REST 헤더 `X-Session-Id`와 WS `join`에 함께 보낸다. 서버는 UUID 형식이 아니면 거부한다(REST 422, WS `error invalid_session`). 같은 탭에서 새로고침하면 같은 세션, 새 탭이면 새 세션이다.
- 알려진 한계(MVP): 세션은 클라이언트가 만든 값이라 새 탭으로 쿨다운을 우회할 수 있다. REST 제보는 WS 입장 없이도 호출할 수 있다.
- 닉네임(입력): 앞뒤 공백 제거 후 1~10자, **`#` 금지**, 금칙어 필터 통과 필수. 중복은 허용한다.
- 표시 이름(ADR-029): 서버가 `입력닉네임#태그`로 만든다. 태그 = HMAC-SHA256(서버 비밀값 `NICKNAME_TAG_SECRET`, `session_id`) 16진수 앞 4자리. 같은 `session_id`면 재접속해도 같다. 클라이언트는 태그를 붙이지 않고 입력 닉네임만 보낸다(`join`·`POST /api/reports`). 서버가 보내는 모든 `nickname`(`welcome.you`·`Player`·`chat`·`RecentReport`)과 SQLite에 저장되는 제보 닉네임은 표시 이름이다. `#`이 든 닉네임은 WS `invalid_nickname`, REST 422 `invalid_nickname`.

### 5.2 REST
| Method / Path | 요청 | 응답 |
|---|---|---|
| `GET /api/health` | - | `200 {"status":"ok"\|"degraded","llm_provider":"mock"\|"vllm","llm":"ok"\|"down"\|"mock"}`. `mock`이면 `llm:"mock"`. `vllm`이면 `GET {VLLM_BASE_URL}/models`(타임아웃 2초)로 확인하고 결과를 **30초 캐시**(동시 호출은 락으로 1회만 확인)해 외부 감시가 자주 불러도 vLLM에 부담이 없다. LLM이 죽어도 HTTP는 **200**(`status:"degraded"`, `llm:"down"`) — 외부 감시는 본문 키워드 `"llm":"down"`/`"degraded"`로 구분하고, 앱이 죽으면 응답 자체가 없다. 내부 주소·모델명은 응답·로그에 싣지 않는다 |
| `POST /api/reports` | 헤더 `X-Session-Id`, body `{"nickname": str(1~10), "location_hint": str(0~30, 기본 ""), "text": str(1~120)}` | `201 {"report_id": int, "result": WeatherReportHarnessOutput, "is_fallback": bool}` / `429 {"detail":"cooldown","retry_after_seconds": int}` (ADR-019) / `422` 입력 오류·금칙어 |
| `GET /api/board` | - | `200 BoardSnapshot` + 읽기 전용 `player_count`(현재 입장 중 플레이어 수, 관람자 제외)·`capacity`(방 정원) — 입장 모달 '현관' 표시용(ADR-070). 두 필드는 REST에만 있고 WS의 `board`에는 없다 |

처리 순서(`POST /api/reports`): 입력 검증 → 금칙어(닉네임·본문·위치 힌트) → 쿨다운 확인·설정 → 하네스 → SQLite 저장 → (폴백·`safety_flag`가 아니면) Redis 집계 → `BoardSnapshot` → `report_added` 브로드캐스트. 422가 나면 쿨다운을 소모하지 않는다. 하네스가 폴백이어도 쿨다운은 소모된다.

`BoardSnapshot`:
```json
{
  "region_code": "SEOUL_GANGNAM",
  "window_minutes": 60,
  "top_keywords": [{"keyword": "칼바람", "count": 5}],
  "active_props": ["UMBRELLA"],
  "prop_reporter_counts": {"UMBRELLA": 3, "MUFFLER": 1},
  "recent_reports": [{"report_id": 1, "nickname": "a", "weather_mood": "CHILLY_WIND", "summary_line": "...", "board_callout": "...", "gear_props": ["MUFFLER"], "created_at": "ISO8601(UTC)"}],
  "dominant_mood": "CHILLY_WIND",
  "mood_counts": {"CHILLY_WIND": 3, "SUDDEN_RAIN": 1},
  "generated_at": "ISO8601(UTC)",
  "kma": null
}
```
- `kma`: 기상청 실황(§5.6, ADR-050). 기능이 꺼져 있거나 아직 한 번도 수집 못 했으면 `null`. WebSocket `welcome`·`report_added`·`board_updated`의 `board`에도 같은 필드가 실린다.
- 집계 대상(`top_keywords`·`active_props`·`prop_reporter_counts`·`dominant_mood`): 60분 윈도우 안의, 폴백이 아니고 `safety_flag=false`인 제보.
- `top_keywords`: 제보 단위 빈도 내림차순(동률은 최근 등장 순), 최대 8개.
- `active_props`: 고유 제보자 수 ≥ `PROP_MIN_DISTINCT_REPORTERS` (ADR-009), `06-assets-2d.md` §2 목록 순서로 정렬. `prop_reporter_counts`는 1명 이상인 소품만.
- `recent_reports`: SQLite에서 폴백이 아니고 `safety_flag=false`인 제보 중 최신 10개(최신순). **60분 윈도우를 적용하지 않는다**(ADR-020). 나머지 항목만 60분 집계다.
- `dominant_mood`: 윈도우 내 최빈 `weather_mood`(`UNCLEAR` 제외, 동률은 가장 최근 것, 없으면 `UNCLEAR`).
- `mood_counts`: 같은 윈도우의 `weather_mood`별 제보 수(`UNCLEAR` 제외, 많은 순). 광장 날씨 연출(§4.3)이 '다수 기상'과 표본 수를 판단하는 데 쓴다. 구버전 서버에는 없을 수 있다(클라이언트는 선택 필드로 처리). 변하면 `board_updated`를 보낸다.
- 시각은 서버 UTC epoch 초로 계산하고, 응답은 ISO8601 UTC 문자열.

### 5.3 WebSocket `GET /ws/room`
모든 메시지는 `{"type": str, ...}` JSON. 좌표는 타일 좌표(정수). 브로드캐스트는 player와 관람자 **모든 연결**에 보낸다.

클라이언트 → 서버
| type | 필드 | 규칙 |
|---|---|---|
| `join` | `session_id`, `nickname`, `character`(`"m"`\|`"f"`, 선택), `color`(0~7 정수, 선택) | 연결 후 첫 메시지여야 함. 역할은 서버가 정원으로 결정. `character`는 캐릭터 종류(남·여, ADR-041): 허용값 외·누락은 `m`. `color`는 옷 색(ADR-047): 범위 밖·누락은 null=클라이언트가 닉네임 태그로 자동(ADR-035). 같은 `session_id` 재접속은 서버가 가진 현재 외형을 유지 |
| `sit` | `sitting`(bool, 기본 true) | 벤치에 앉기/일어나기(ADR-048). 앉기는 서버가 플레이어의 **현재 칸 바로 위가 벤치 밑동 칸**인지(`Tilemap.can_sit_at`)와 같은 칸에 이미 앉은 사람이 없는지 검증한다(칸마다 1명, 4칸 벤치·정류장은 4명). 실패하면 본인에게 `sit_rejected`. 관람자는 `invalid_message`. 앉으면 `dir`은 `down` |
| `appearance` | `kind`(`"m"`\|`"f"`), `color`(0~7 정수) | 입장 후 외형 변경(ADR-047). 값이 잘못되면 조용히 무시. 1초에 1회(`APPEARANCE_MIN_INTERVAL_MS`), 초과 시 `appearance_rejected`. 관람자도 보낼 수 있고 승격 때 반영 |
| `move` | `x`, `y` | player만. 현재 위치에서 상하좌우 인접 1칸, 맵 안, 통과 가능 타일. 서버 최소 간격 100ms(클라이언트는 120ms 간격으로 전송 — 네트워크 지터 여유) (ADR-016) |
| `chat` | `text`(앞뒤 공백 제거 후 1~40자) | player만, 1초 1회, 금칙어 필터 (ADR-018) |
| `promote` | - | 관람자만. 빈자리 있으면 선착순 전환 (ADR-008) |

서버 → 클라이언트
| type | 필드 | 비고 |
|---|---|---|
| `welcome` | `you: {session_id, nickname, role, character}`, `players: [Player]`, `board: BoardSnapshot`, `capacity: int`, `player_count: int`, `recent_chat: [ChatEntry]` | `Player = {session_id, nickname, x, y, dir, character, color, sitting}`(`sitting` = 벤치에 앉은 상태, ADR-048 — 스냅샷·재접속·외형 변경(`player_updated`)에도 유지, 이동하면 서버가 false로 되돌린다; `character` = `m`·`f`, `color` = 0~7 또는 null — null이면 클라이언트가 닉네임 태그로 색 변형을 정함). `role`이 `player`면 `players`에 본인 포함 |
| `player_joined` | `player: Player` | 입장 또는 관람자 전환 시 |
| `player_updated` | `player: Player` | 외형 변경 알림(ADR-047). player는 방 전체에, 관람자는 본인에게만. 클라이언트는 위치·이동 상태를 유지한 채 텍스처·애니메이션만 교체 |
| `player_sat` | `session_id`, `sitting`, `x`, `y`, `dir` | 앉기/일어나기 알림(ADR-048). 방 전체에 전송. 논리 칸(x,y)은 벤치 바로 아래 칸 그대로이고 그림만 좌석 위치로 올린다 |
| `sit_rejected` | `reason: "no_bench"\|"taken"` | 본인에게만 |
| `appearance_rejected` | `reason: "rate_limited"` | 본인에게만 |
| `player_left` | `session_id` | 퇴장 시 (관람자 퇴장은 알리지 않음) |
| `player_moved` | `session_id`, `x`, `y`, `dir` | `dir`은 서버가 이동 방향으로 계산: `up`\|`down`\|`left`\|`right`. 본인에게도 보냄. 앉아 있던 플레이어의 이동이면 이 메시지가 곧 일어서기(별도 `player_sat` 없음, ADR-048) |
| `move_rejected` | `x`, `y`, `dir` | 서버가 확정한 현재 위치. 본인에게만 |
| `chat` | `session_id`, `nickname`, `text` | 필터 통과 후 브로드캐스트 |
| `chat_rejected` | `reason: "banned"\|"rate_limited"\|"spectator"\|"invalid"` | 본인에게만 |
| `capacity` | `player_count`, `capacity`, `seat_available: bool` | player 수가 바뀔 때 브로드캐스트 |
| `promoted` | `you: {...}`, `player: Player` | 관람자 → player 전환 성공(본인). 다른 연결에는 `player_joined` |
| `promote_rejected` | `reason: "full"\|"not_spectator"` | 본인에게만 |
| `report_added` | `report: RecentReport`, `board: BoardSnapshot` | 집계 대상 제보가 처리되면 브로드캐스트 (폴백·`safety_flag` 제보는 보내지 않음) |
| `board_updated` | `board: BoardSnapshot` | 60초 주기 재계산에서 `active_props`·`top_keywords`·`dominant_mood`가 바뀌었을 때 |
| `error` | `code`, `message` | `join_required`, `invalid_message`, `invalid_session`, `invalid_nickname`, `room_full`(관람자 정원도 초과 → 전송 후 연결 종료), `replaced`(같은 세션의 새 연결이 들어와 이 연결을 종료) |

- 채팅 기록(ADR-051, T26): `chat` 브로드캐스트에 `ts`(ISO8601 UTC)가 추가되었다. 서버는 검증을 통과한 채팅만 최근 100개(ADR-069, 기존 30)·30분 동안 메모리 링버퍼(`RoomManager._chat_log`, DB·Redis 저장 없음, 재시작 시 소실)에 보관하고, `welcome.recent_chat`에 오래된 것부터 `ChatEntry = {ts, session_id, nickname(표시 이름), text}`로 담아 보낸다. 퇴장한 사람의 글도 닉네임으로 남는다. 입장·제보 알림 줄은 서버가 따로 저장하지 않고 클라이언트가 기존 `player_joined`·`report_added`로 만들어 기록 창에 붙인다(재입장 시 알림 줄은 사라짐). 클라이언트는 최대 100줄을 보관하고 입장(재입장) 시 스냅샷으로 통째로 다시 채운다. 순수 로직은 `client/src/ui/chatLogModel.ts`, DOM은 `ui/chatLog.ts`.
- 구현 메모(T5): `capacity`·`player_joined`는 입장·승격한 본인을 제외한 연결에 보낸다(본인은 `welcome`/`promoted`로 받음). 관람자의 `move`는 `error invalid_message`. `BOARD_REFRESH_SECONDS=0`이면 주기 작업을 끈다(테스트용). `report_added`로 이미 보낸 보드는 `board_updated` 비교 기준에 반영된다.
- 같은 `session_id`로 다시 접속하면 이전 연결에 `error replaced`를 보내고 닫은 뒤, 새 연결이 그 자리(역할·위치)를 이어받는다.
- 잘못된 JSON이나 알 수 없는 `type`은 `error invalid_message`로 응답하고 연결은 유지한다.

### 5.4 설정값 (`server/app/config.py`, 환경변수 `WC_` 접두사, `server/.env` 로드)
| 이름 | 기본값 | 근거 |
|---|---|---|
| `LLM_PROVIDER` | `mock` | CLAUDE.md §2. `vllm`인데 `VLLM_MODEL`이 비어 있으면 시작 시 오류 |
| `VLLM_BASE_URL` | `http://127.0.0.1:8000/v1` | ADR-004 (실값은 `.env`) |
| `VLLM_MODEL` | `""` | 미정 |
| `VLLM_TIMEOUT_SECONDS` | `8` | |
| `VLLM_MAX_CONCURRENCY` | `8` | ADR-036. vLLM 동시 호출 상한(`--max-num-seqs`와 같게) |
| `VLLM_MAX_QUEUE` | `16` | ADR-036. 슬롯 대기 상한, 초과하면 즉시 폴백(`ProviderBusy`) |
| `ROOM_CAPACITY` | `20` | ADR-007 |
| `SPECTATOR_CAPACITY` | `100` | ADR-008 |
| `PROP_WINDOW_MINUTES` | `60` | ADR-009 |
| `PROP_MIN_DISTINCT_REPORTERS` | `2` | ADR-009 |
| `REPORT_COOLDOWN_SECONDS` | `300` | ADR-019 |
| `MOVE_MIN_INTERVAL_MS` | `100` | ADR-016 |
| `CHAT_MIN_INTERVAL_MS` | `1000` | ADR-018 |
| `BOARD_REFRESH_SECONDS` | `60` | §5.3 `board_updated` |
| `REPORT_RETENTION_DAYS` | `7` | ADR-026. `created_at` 기준 보관 일수, 초과 행은 기동 시 1회 + 1시간마다 삭제. 0 이하면 삭제 안 함 |
| `NICKNAME_TAG_SECRET` | `""` | ADR-029. 비어 있으면 `NICKNAME_TAG_SECRET_PATH`의 파일 값을 쓰고, 파일이 없으면 무작위 값을 한 번 생성·저장 |
| `NICKNAME_TAG_SECRET_PATH` | `data/nickname_tag_secret` | 상대 경로는 `server/` 기준. gitignore 대상(`server/data/`), 권한 0600 |
| `REDIS_URL` | `redis://127.0.0.1:6379/0` | ADR-010·011 |
| `USE_FAKE_REDIS` | `false` | 테스트·오프라인 |
| `SQLITE_PATH` | `data/weather_chat.db` | ADR-010. 상대 경로는 `server/` 기준으로 해석하고 상위 폴더를 자동 생성 |
| `MAP_PATH` | `../client/public/assets/maps/gangnam_plaza.json` | ADR-016. 상대 경로는 `server/` 기준으로 해석(실행 위치와 무관) |
| `KMA_PROVIDER` | `auto` | ADR-050. `auto`=키가 있으면 `real`, 없으면 `off`. `mock`=오프라인·데모용 고정값. `real`인데 키가 없으면 시작 시 오류 |
| `WEATHER_OPEN_API_KEY` / `WEATHER_OPEN_API_ENDPOINT` | `""` / 공공데이터포털 `VilageFcstInfoService_2.0` | ADR-050. `WC_` 접두사 **없음**, 루트 `.env`(+ `server/.env`)에서 읽는다. 키는 `SecretStr`, 로그·응답·예외에 쓰지 않음 |
| `KMA_NX` / `KMA_NY` | `61` / `126` | 강남구 격자 |
| `KMA_REFRESH_SECONDS` | `600` | 수집 주기(0이면 주기 작업 끔). 실패 시 `interval×2^연속실패` 지수 백오프, 최대 `KMA_MAX_BACKOFF_SECONDS`(1800) |
| `KMA_STALE_SECONDS` | `5400` | 마지막 성공이 이보다 오래되면 `stale=true`(클라이언트 '지연') |
| `KMA_TIMEOUT_SECONDS` | `8` | |
| `CLIENT_DIST_PATH` | `../client/dist` | 빌드된 클라이언트 서빙(단일 출처, ADR-023). 상대 경로는 `server/` 기준. 없으면 경고 로그만 남기고 `/` 는 안내 404. 해시 번들 `/assets/index-*.js·css` 는 immutable 1년, `index.html` 은 no-cache, 그 외 `/assets/**` 는 `max-age=300` |

### 5.6 기상청 실황 수집 (`server/app/kma/`, ADR-050)
- **구성:** `KmaProvider`(Protocol, `fetch(now)->KmaSnapshot`) ← `KmaApiProvider`(httpx, 실제) / `MockKmaProvider`(고정 겨울값). `KmaService`가 주기 작업(기본 10분)·지수 백오프·마지막 성공값 보관(메모리 + Redis `wc:kma:latest`, TTL 6시간, 재시작 시 복구)을 맡고, `app.state.kma`(비활성이면 `None`)로 노출한다. LLM 호출부와 같은 Provider+Mock 원칙(CLAUDE.md §2).
- **호출(강남구 nx=61, ny=126, `dataType=JSON`):** `getUltraSrtNcst`(실황: T1H·RN1·PTY·REH·WSD·VEC)는 매 주기, `getUltraSrtFcst`(SKY·PTY·T1H 다음 5시간)는 발표시각이 바뀔 때만, `getVilageFcst`(오늘 TMN·TMX·POP)는 발표시각이 바뀔 때만(TMN/TMX가 늦은 발표분에 없으면 오늘 02시 발표분을 1회 더) → 하루 약 200회. 예보 두 종이 실패해도 실황만으로 카드를 내고 이전 성공값을 유지한다.
- **발표시각(`times.py`, KST 순수 함수·테스트):** 실황 = 정시, 10분 전이면 직전 시각 / 초단기예보 = HH30, 45분 이후 제공 / 단기예보 = 02·05·…·23시, 10분 이후 제공.
- **정규화(`models.KmaSnapshot`):** `observed_at`(KST ISO), `temp_c`, `feels_like_c`, `rain_mm`, `precip`(NONE·RAIN·RAIN_SNOW·SNOW·SHOWER·DRIZZLE·DRIZZLE_SNOW·SNOW_FLURRY, PTY 코드표), `sky`(CLEAR·PARTLY_CLOUDY·CLOUDY — 실황에는 하늘이 없어 초단기예보 가장 가까운 시각 값), `humidity`, `wind_speed`(m/s), `wind_dir_deg`·`wind_dir_label`(8방위 '북서풍'), `temp_min`·`temp_max`·`pop`, `hourly`(다음 5시간), `fetched_at`, `stale`, `source:"기상청"`. `stale`은 읽는 시점에 `now - 마지막 성공 > KMA_STALE_SECONDS`로 계산.
- **체감온도(`feel.py`):** 기온 ≤10℃ & 풍속 ≥1.3m/s → 기상청 겨울 공식(V=km/h), 기온 ≥25℃ & 습도 있음 → 기상청 여름(Stull 습구) 공식, 그 외 기온 그대로.
- **키 처리:** 인코딩 키(`%2B` 등)면 한 번 풀어 httpx 이중 인코딩을 막는다. XML 오류 응답(SERVICE_KEY_IS_NOT_REGISTERED 등)·HTTP 오류·`resultCode≠00`은 `KmaError`로 바꾸며, 메시지에 URL·키가 들어가지 않는다(httpx 로거도 WARNING으로 올려 요청 URL 로그 차단).
- **API:** 실황은 `BoardSnapshot.kma`로 제공(§5.2), 시간대별 예보는 `GET /api/kma/forecast`(아래). 현황판 서명(`RoomManager._signature`)에 `(observed_at, temp_c, sky, precip, stale)`을 포함해, 실황이 바뀌면 `board_updated`로 밀어 준다.
- **시간대별 예보 (ADR-053, T28):** `GET /api/kma/forecast`(보드 스냅샷은 키우지 않는다, `Cache-Control: public, max-age=60`)가 캐시된 `KmaForecast`를 돌려준다. 단기예보 `getVilageFcst`(발표 시각이 바뀔 때만 호출, `numOfRows=1000`, `totalCount`가 크면 최대 5쪽까지)의 응답을 `KmaApiProvider._memo`에 원본 items로 보관하고, `provider.forecast(now)`(네트워크 호출 없음)가 오늘·내일(KST) 1시간 칸으로 정규화한다. TMP·SKY·PTY·POP·PCP·SNO·REH·WSD·VEC + TMN/TMX. 가까운 몇 시간은 초단기예보(T1H·SKY·PTY·RN1·REH·WSD·VEC)로 덮어쓰고(`src:"ultra"`), POP·SNO는 단기 값 유지. `PCP`/`SNO` 문자열은 `parse_amount`: '강수없음'·'적설없음'·'-'→0, '1mm 미만'→0.1, '30.0~50.0mm'·'50.0mm 이상'→상한값(50.0), '2.5mm'→2.5. `KmaService`가 수집 때마다 `provider.forecast`를 호출해 메모리 + Redis `wc:kma:forecast`(TTL 6시간)에 보관하고, 응답의 `stale`은 읽는 시점에 계산한다. 실패하면 이전 값을 유지한다.
  - 응답 `KmaForecast`: `source:"기상청"`, `available`, `reason`(`disabled`=기능 꺼짐 | `pending`=수집 전 | `no_data`), `announced_at`(단기예보 발표 기준 KST ISO), `fetched_at`, `stale`, `days[]`(오늘·내일 최대 2개: `date`, `temp_min`, `temp_max`, `hours[]`). 칸 `ForecastHour`: `time`(KST 정시), `sky`, `precip`, `temp_c`, `pop`, `rain_mm`, `snow_cm`, `humidity`, `wind_speed`(m/s), `wind_dir_deg`, `src`(`short`|`ultra`). 오늘은 발표 시각 이후 칸만 있다(지난 시각 칸 없음). Mock provider도 같은 형태(오늘 0시 직전부터·내일 24칸, 내일 오후 비).
  - **클라이언트(`ui/forecastWindow.ts` + 순수 `forecastModel.ts`, `pixelDraw.ts`):** 도트 게임 메뉴 창(계단 모서리 테두리·정수 3배 캔버스·Galmuri 폰트). 열기: 전광판 클릭/탭(이전의 '현황판 기상청 카드로 스크롤'은 창의 '현황판 카드' 버튼으로 이동), 현황판 기상청 카드 '시간대별 예보' 버튼, 단축키 `F`(한글 자판 `ㄹ`·`KeyF` 포함; 입력창 포커스·다른 모달·터치·IME 중에는 무시, 창 안에서 다시 누르면 닫힘). 닫기: Esc·바깥 클릭·✕, Tab 포커스 트랩, 닫으면 이전 포커스 복귀. 탭 오늘/내일(←→), 상단 요약(최저/최고·대표 하늘·최대 강수확률), 시간별 칸(시각·하늘 아이콘 10종(해·달·구름많음·구름많음(밤)·흐림·비·소나기·눈·비/눈·?)·기온 계단 선 그래프+디더 채움·기온·강수확률 막대·강수 mm(눈은 cm)·바람 화살표 8방향+m/s), 현재 시각 칸 강조, 하단 '출처: 기상청 · 발표 HH:MM'(`stale`이면 '⚠ 업데이트 지연'). 데이터 없음·불러오기 실패는 도트 '?' 아이콘+안내+'다시 불러오기'. 밤 판정은 월별 일출·일몰 근사표(`isNightHour`). 휴대폰 ≤600px는 전체 화면 시트(시간 줄만 창 안에서 가로 스와이프), 데스크톱은 마우스 끌기 스크롤. 열림 애니메이션은 `prefers-reduced-motion`이면 끈다.
- **하네스와 실황 (ADR-067, ADR-050 개정):** 기상청 실황은 **모델(제공자)에 넘기지 않는다**(제보 해석 오염 방지). `run_harness(text, hint, provider, kma)`의 `kma`(최신 `KmaSnapshot`, 없으면 `None`)는 후처리 `harness/gap.py`가 `forecast_gap`을 서버에서 계산하는 데만 쓴다. `stale`이거나 데이터가 없으면 모델이 낸 gap을 그대로 둔다. `safety_flag=true`도 손대지 않는다. 규칙 표(체감 = `feels_like_c`, 없으면 `temp_c`; 임계값은 `gap.py` 상수 `HOT_MATCH_MIN=25`·`COLD_MATCH_MAX=8`·`COLD_MUCH_MIN=17`):

| 분위기 | 조건 | forecast_gap |
|---|---|---|
| HOT·HUMID_STUFFY | 체감 ≥ 25°C | MATCHES_FORECAST |
| HOT·HUMID_STUFFY | 체감 < 25°C | WARMER_OR_HUMIDER_THAN_FORECAST |
| BITING_COLD·CHILLY_WIND | 체감 ≤ 8°C | MATCHES_FORECAST |
| BITING_COLD·CHILLY_WIND | 8 < 체감 ≤ 17°C | COLDER_THAN_FORECAST |
| BITING_COLD·CHILLY_WIND | 체감 > 17°C | MUCH_COLDER_THAN_FORECAST |
| SUDDEN_RAIN·HEAVY_RAIN_WIND·SNOW_SLIPPERY | 실황 강수 없음 | UNEXPECTED_PRECIPITATION_OR_WIND |
| SUDDEN_RAIN·HEAVY_RAIN_WIND·SNOW_SLIPPERY | 실황 강수 있음 | MATCHES_FORECAST |
| MILD_OK·UNCLEAR | - | MATCHES_FORECAST |

  제보가 '예보/예상/생각/기대보다'를 직접 말하면 추위는 한 단계 위로('훨씬·너무·엄청·많이·완전'이 있으면 최대로), 더위(체감 ≥ 25°C로 MATCHES일 때)는 WARMER로 올린다. 모델은 실황을 모른 채 gap을 '제보가 비교를 직접 말할 때만, 아니면 MATCHES_FORECAST'로 낸다. 바뀌면 INFO 로그 `gap A→B`.
- **클라이언트:** 현황판 '기상청 실황 · 강남구' 카드(`ui/kmaView.ts` 순수 문구 함수 + `boardPanel.ts`): 큰 기온·체감·하늘 아이콘(이모지)·강수·바람·습도·오늘 최저/최고·강수확률·관측 시각·'출처: 기상청', '기상청 체감 vs 광장 분위기(dominant_mood)' 한 줄. 없으면 '기상청 정보 없음', `stale`이면 흐리게 + '⚠ 업데이트 지연 중'.

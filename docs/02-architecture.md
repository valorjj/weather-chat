# 02. 시스템 아키텍처 및 데이터 규격

## 1. 전체 구성도

- **Frontend (2D Web Client):** 브라우저 기반 2D 캔버스(Phaser 3, ADR-006; Vite + TypeScript, 바닐라 DOM UI, ADR-015) + 제보 입력창 + 강남구 날씨 현황판 오버레이
- **Backend (운영 호스트):** 지금은 Mac 한 대(launchd, `infra/launchd/`). ADR-192에 따라 모델 서버 PC의 WSL(systemd `weatherchat-{redis,app,worker,tunnel}`, `infra/systemd/`)로 옮긴다 — 전환 절차 `16-wsl-cutover.md`. 옮긴 뒤 앱은 같은 PC의 vLLM을 그 PC tailnet IP로 부른다(ADR-193).
  - REST API: 제보 접수, vLLM 하네스 호출(제보 워커 프로세스로 비동기 처리 가능, ADR-174·175), 현황판 데이터 조회
  - WebSocket: 장소별 방(Room, `RoomHub`가 장소 1개당 방 1개 지연 생성, ADR-091; 처음 MVP는 강남구 단일 방) 캐릭터 위치·옷차림(`outfit`), 입장/퇴장, 말풍선, 소품 상태 브로드캐스트
  - Storage: SQLite(제보·하네스 로그) + Redis(60분 키워드/소품 카운터, 방 상태) — ADR-010
- **Inference Node (Windows 11 + RTX 4060 Ti 8GB):**
  - vLLM OpenAI 호환 서버 (`http://<TAILSCALE_IP>:8000/v1/chat/completions`)
  - 4비트 양자화 경량 한국어/다국어 LLM 사용

## 2. vLLM 하네스 파이프라인

1. **전처리(Pre-process):** 입력 길이 제한(예: 120자), 공백 정리, 개인정보(전화번호·상세 주소) 패턴 마스킹
2. **추론(Structured Output):** `response_format`에 아래 JSON Schema를 전달해 형식 강제
3. **검증 및 폴백(Post-process):** 스키마 및 `enum` 유효성 검증, 타임아웃/오류 시 안전한 기본 카드(`UNCLEAR`) 반환
4. **컨텍스트 집계(Aggregator):**
   - 최근 60분 내 해당 지역(구·시)의 제보 `keywords` 빈도 집계(처음엔 강남구 1곳, ADR-091부터 지역별)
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
    "region_code": {
      "type": "string",
      "enum": [
        "SEOUL_JONGNO",
        "SEOUL_JUNG",
        "SEOUL_YONGSAN",
        "SEOUL_SEONGDONG",
        "SEOUL_GWANGJIN",
        "SEOUL_DONGDAEMUN",
        "SEOUL_JUNGNANG",
        "SEOUL_SEONGBUK",
        "SEOUL_GANGBUK",
        "SEOUL_DOBONG",
        "SEOUL_NOWON",
        "SEOUL_EUNPYEONG",
        "SEOUL_SEODAEMUN",
        "SEOUL_MAPO",
        "SEOUL_YANGCHEON",
        "SEOUL_GANGSEO",
        "SEOUL_GURO",
        "SEOUL_GEUMCHEON",
        "SEOUL_YEONGDEUNGPO",
        "SEOUL_DONGJAK",
        "SEOUL_GWANAK",
        "SEOUL_SEOCHO",
        "SEOUL_GANGNAM",
        "SEOUL_SONGPA",
        "SEOUL_GANGDONG",
        "GG_SUWON",
        "GG_YONGIN",
        "GG_SEONGNAM",
        "GG_ANSAN",
        "GG_ANYANG",
        "GG_GWANGMYEONG",
        "GG_GWACHEON",
        "GG_GUNPO",
        "GG_UIWANG",
        "GG_HANAM",
        "GG_BUCHEON",
        "GG_SIHEUNG"
      ]
    },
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

- **정본(canonical) 스키마 파일:** 위 JSON을 `server/app/harness/weather_report.schema.json`에 그대로 둔다. 이것이 하네스 밖으로 나가는 계약이고 Pydantic 모델이 검증한다. 둘의 일치는 테스트로 확인한다(Pydantic이 생성하는 `$defs`/`title`이 붙은 스키마를 vLLM에 보내지 않는다).
- **정본 계약 vs 모델용 스키마(ADR-188·189, 2026-12-16):** vLLM `response_format`에는 정본이 아니라 `load_model_schema()`(정본에서 `region_code`·`region_label`을 뺀 것)를 보낸다. 지역은 사용자가 고른 장소로 서버가 이미 정하고 있어서 모델에게 묻지 않는다(출력 토큰·프롬프트 절감, 15-experiments '실험 4 운영 적용'). few-shot 응답·시스템 프롬프트에도 지역 필드가 없고, `postprocess`가 검증 전에 서버 지역값을 채우므로 이후 경로와 Mock·규칙 정리기 출력은 정본 그대로다.
- **폴백 카드(`UNCLEAR`)** 고정값: `region_label`=선택한 지역 이름(기본 "강남구"), `weather_mood="UNCLEAR"`, `forecast_gap="MATCHES_FORECAST"`, `summary_line="제보를 정리하지 못했어요"`, `keywords=["확인중"]`, `gear_props=[]`, `board_callout=""`, `safety_flag=false`. 폴백 제보는 SQLite에만 저장하고 **집계·현황판·`report_added` 브로드캐스트에서 제외**한다.
- **vLLM 불통 시 규칙 정리기 예비(ADR-096, `harness/pipeline.py`):** 제공자가 연결 실패·타임아웃·`ProviderBusy`(대기열 초과)·그 밖의 호출 오류로 실패하면 `providers/mock.py`의 `rule_clean()`(비·우산·추워·장갑·눈·바람·더워 등 규칙)으로 한 번 더 정리한다. 지역 강제·일관성 보정(ADR-063)·gap 계산(ADR-067)은 같은 `finish()`를 거친다. 규칙이 못 잡으면 위 폴백 카드. 스키마 검증 실패·빈 문장은 예비 없이 폴백. 정리 경로는 `HarnessResult.source`(`llm`/`rules`/`fallback`)로 구분해 `llm`이 아니면 INFO 로그를 남기고, SQLite `reports.result_json` 안 `_meta.source`에만 기록한다(응답·집계에는 안 나감, 열 추가 없음). 실제 모델 점검 스크립트(`vllm_probe`·`vllm_concurrency`)는 `rules_backup_enabled=False`로 예비 경로를 끈다. 폴백 카드의 화면 문구는 클라이언트가 '정리 도우미가 쉬는 중이에요'로 보여 준다(서버 `summary_line` 고정값은 그대로).
- **후처리 보정:** `region_code`·`region_label`을 호출부가 넘긴 지역(`run_harness(region=)`, 없으면 강남구)으로 채운다. 모델용 스키마에는 이 두 필드가 없고, 모델이 내도 버린다(ADR-089·188). 스키마 enum은 `regions.json` 37개 코드, 프롬프트의 지역 이름도 그 지역. 길이 초과 문자열은 최대 길이로 자르고, `keywords`의 빈 문자열·중복은 제거(결과가 0개면 폴백). `gear_props`에 `NONE`이 다른 값과 섞이면 `NONE` 제거, 중복 제거. 보정 후에도 Pydantic 검증 실패 시 폴백.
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
│  │  ├─ room/             # broadcaster.py(인터페이스), manager.py, hub.py(장소별 방, ADR-091), tilemap.py, wardrobe.py(outfit 허용 목록·정규화, ADR-073), ws.py
│  │  ├─ regions/          # regions.json(지역 37 + 장소 38, `tools/build_regions.py`가 생성) + 로더 (ADR-088·092)
│  │  ├─ kma/              # 기상청 수집·KmaHub(격자별, ADR-090)
│  │  └─ api/              # health.py, reports.py, board.py, places.py
│  └─ tests/
├─ client/                 # Vite + TypeScript + Phaser 3 (ADR-006·015)
│  ├─ index.html, vite.config.ts, tsconfig.json, package.json
│  ├─ public/assets/       # tiles/ characters/({m,f}_0..7.png + _sit(+ _sit_n), 색 변형은 닉네임 태그로 결정: game/characterVariant.ts; 하위 폴더 `hair_*/`·`hair_pony_hat/`·`hair_bun_hat/` = 헤어스타일 몸 시트, T86) props/ decor/ wardrobe/ maps/ fonts/ (docs/06-assets-2d.md; ui/는 빈 폴더)
│  └─ src/
│     ├─ main.ts           # Phaser 설정 (§4.2)
│     ├─ assets/manifest.ts# 에셋 키 ↔ 경로·프레임 규격 단일 관리 (ADR-012)
│     ├─ protocol/         # REST·WS 메시지 타입 (§5와 1:1)
│     ├─ net/              # ws client, api client
│     ├─ scenes/           # BootScene, PlazaScene
│     ├─ game/             # 순수 함수·연출: signal.ts(신호 주기, ADR-102), timeOfDay.ts·todFx.ts·vehicleLights.ts(시간대·밤 불빛, ADR-101), traffic.ts·taxi.ts, wardrobe.ts(옷 목록·추천, ADR-073), mapFeatures.ts, placeSign*.ts, viewScale.ts, chatWeather.ts 등
│     └─ ui/               # 바닐라 DOM 오버레이 (입장, 제보, 현황판, 관람 배너)
├─ tools/gen_placeholder_assets.py  # 임시 플레이스홀더 맵·거치대 받침 생성 (표준 라이브러리만, 외부 다운로드 없음)
├─ tools/build_character_tinytown.py # (옛, ADR-040·041에서 PixelLab 치비 `build_character_pixellab.py`로 대체됨) 캐릭터 시트 자체 제작 도트 생성 (ADR-035)
├─ tools/                  # build_pixellab_tiles.py·map_variants.py(맵 변형)·build_regions.py·build_traffic_light.py·build_wardrobe_pixellab.py·build_bus_red2_pixellab.py 등
└─ infra/redis.conf        # ADR-011
```

### 4.1 공유 맵 파일
- 경로: `client/public/assets/maps/gangnam_plaza.json`(변형 0, 처음 MVP의 맵; 변형 1~5는 아래 '변형' 항목) (Tiled JSON, orthogonal, 16px, **30 x 20 타일**). 서버는 설정값 `MAP_PATH`로 같은 파일을 읽어 충돌을 검증한다(ADR-016).
- 레이어:
  - `ground`: 타일 레이어(표시용). 보도블록↔차도 경계를 코너 규칙으로 이은 Wang 바닥 타일 16종 + 횡단보도(16)·중앙선(17) 타일을 쓴다(ADR-042·046). 차도 위아래 경계 칸은 절반이 보도블록인 경계 타일이다.
  - `decor`: 타일 레이어(표시용, 맨 끝 배열). 투명 배경 타일(현황판 표지판)을 `ground` 위에 겹쳐 그린다(클라이언트 depth 1, 캐릭터·받침보다 아래). 서버는 읽지 않으며 충돌은 `collision`만 따른다. 근거: 배경이 포함된 타일은 바닥 종류가 바뀔 때마다 색 네모가 비쳐 보이기 때문(ADR-032).
  - `collision`: 타일 레이어. gid가 0이 아니면 통과 불가. 클라이언트에서는 보이지 않게 둔다.
  - `objects`: 오브젝트 레이어. 각 오브젝트는 `type` 필드로 구분하고(`spawn` 8개, `board` 1개(호환용, 그리지 않음), `prop_stand` 6개(호환용, 그리지 않음)), 좌표는 **타일 좌상단 픽셀**(16의 배수)이며 서버·클라이언트는 `x/16, y/16`으로 타일 좌표를 얻는다. `prop_stand`는 `name`에 `gear_props` 값(`UMBRELLA` 등)을 넣어 소품별 위치를 고정한다.
  - **`decor_image` 오브젝트(표시 전용, ADR-046·054~059):** 스카이라인+거리 외벽 `street_row`(30x4칸 = 480x64)·발밑 띠 `foot_strip`(30x1칸)·버스 정류장 4x2·긴 벤치 4x1·신호등·가로등·가로수·자판기 1x2·택시 승강장(택시 2x2) 등 여러 칸 그림은 `decor/{name}.png`를 별도 이미지로 로드해 `type: "decor_image"`, `name`(이미지 이름), `x/y`(그림 **왼쪽 위** 픽셀, 16의 배수), `width/height`(픽셀)로 배치한다(전체 이름·크기: `06-assets-2d.md` §1). 클라이언트는 그림 아래 가장자리 y를 depth로 써서 캐릭터(depth = 발밑 y)가 그림 앞/뒤로 지나가게 한다(가로등 뒤로 걸으면 가려짐). 예외: `foot_strip`은 depth 2(바닥), `taxi`는 `TaxiStand`가 직접 그려 움직인다(ADR-059). 충돌은 `collision` 레이어에 그림 **밑동 줄만** 칠한다(`foot_strip`은 칠하지 않음). 서버 파서(`tilemap.py`)는 `spawn/board/prop_stand` 외의 type을 무시하되, 이름이 `bench`·`bus_stop`(`SEAT_DECOR`)인 `decor_image`만 읽어 **밑동 칸**(그림 맨 아랫줄 전체, 4칸이면 4칸)을 `Tilemap.benches`로 보관한다(앉기 검증용, ADR-048·055; 테스트로 고정). `board`는 서버가 정확히 1개를 요구하지만 그림·충돌 없이 호환용으로만 남는다(ADR-055). 타일로 잘라 decor 레이어에 넣는 방식은 쓰지 않았다: 장식이 한 장의 그림이라 정렬(depth)·교체가 쉽고 타일셋에 타일이 불어나지 않는다.
  - **차량 연출(ADR-057~059, 클라이언트 전용 장식):** `game/traffic.ts`가 맵의 `bus_lane` 차선(강남: 위 차선 13행 서쪽 진행·아래 차선 15행 동쪽 진행)에 파랑·초록 버스를 번갈아 달리게 한다. 정류장 앞(`stop_x`)이 있는 차선의 버스는 거기서 4.5초 서고, 맵의 `crosswalk`(강남 13~16열·12~16행)에 캐릭터가 있으면 아직 들어가지 않은 버스는 그 앞에서 기다리며 앞차와 10px 안으로 가까워지면 멈춘다. `game/taxi.ts`의 `TaxiStand`는 승강장 택시가 가끔 나가고 돌아오게 한다. 둘 다 서버·충돌과 무관하고 `prefers-reduced-motion`이면 정지한다.
  - **신호등·신호 대기(ADR-102, 클라이언트 전용):** `game/signal.ts`의 순수 함수 `signalAt(nowMs)`가 벽시계로 초록 12초→노랑 3초→빨강 10초(25초 주기)를 정한다(서버 메시지·상태 없음, 같은 방은 같은 신호). `currentSignal()`은 지금 신호를 돌려주고 밤 불빛 번짐(ADR-101)이 이것을 쓴다. `signalAdvance`는 정지선(서쪽 진행=횡단보도 오른쪽 끝, 동쪽 진행=왼쪽 끝)을 넘지 않은 차를 빨강·노랑에서 그 앞에 세우고 이미 넘은 차는 통과시킨다. `Traffic`(버스)과 `TaxiStand`(돌아오는 택시)가 같은 함수를 쓰며 앞차 간격(10px)·정류장 정차·보행자 양보 규칙은 그대로다. 신호등은 맵의 `traffic_light` decor_image(모서리 4곳)를 그대로 쓰되 `PlazaScene`이 신호가 바뀔 때 `traffic_light`(초록)·`traffic_light_y`·`traffic_light_r` 그림으로 갈아 끼운다(맵 JSON 불변). 데모 `?signdemo`에서는 `window.__traffic.clock`으로 시계를 바꿔 볼 수 있다.
  - **연출 위치 오브젝트(ADR-088, 클라이언트 전용, 서버는 무시):** 좌표·크기는 **픽셀**(16의 배수 아님). 클라이언트는 `game/mapFeatures.ts`(`parseMapFeatures`)로 읽고, **해당 오브젝트가 없으면 그 기능을 끈다**(버스·택시·횡단보도 대기·전광판 없음 = 차도 없는 맵도 가능). 값 필드는 Tiled 오브젝트 `properties`(`name`/`type`/`value` 배열)로 둔다.
    - `billboard` (맵에 1개): `x,y` = 전광판 왼쪽 위, `width,height` = 크기(탭 판정에 쓰며 그림 크기는 `game/billboard.ts`의 116x36이라 같아야 한다). 강남: 362,2,116,36.
    - `bus_lane` (차선당 1개, 여러 개): `y` = 버스 그림 윗변(`x`·`width`·`height`는 참고용), `properties`: `dir`(-1 서쪽·1 동쪽), `speed`(px/s), `gap_min`·`gap_max`(다음 버스까지 ms), 선택 `stop_x`(정차할 때 버스 왼쪽 x, 서쪽 진행 차선에서만 쓰며 없으면 정차 없음). 오브젝트 순서와 무관하게 y 오름차순으로 쓴다. 강남: `bus_lane_1`(y194, 서쪽, 34, 9000~17000, stop_x 296)·`bus_lane_2`(y228, 동쪽, 30, 12000~20000).
    - `crosswalk` (1개): `x,y,width,height` = 횡단보도 영역. 버스는 이 영역의 가로 범위 앞에서 기다리고, 영역 안 칸에 캐릭터가 있으면 '사람 있음'이다. 강남: 208,192,64,80(13~16열·12~16행).
    - `taxi_bay` (1개): `x,y,width,height` = 베이 영역(참고용), `properties.lane_front_y` = 정면 택시가 차선에 들어섰을 때의 윗변 y. 주차 자리는 `decor_image` `taxi` 오브젝트가 정하고, 택시가 오가는 차선은 `dir:-1`인 첫 `bus_lane`이다. 둘 중 하나라도 없으면 택시는 움직이지 않고 주차한 그림만 보인다. 강남: 32,144,64,48, lane_front_y 192.
    - `place_sign` (1개, R7·ADR-094): `x,y,width,height` = 장소 이름판 **슬롯**(픽셀). 판은 이 사각형의 아래 가운데에 붙고 내용이 크면 위로 자란다(그림 크기는 `game/placeSign.ts`가 내용으로 계산). depth = 슬롯 아래 y(판 뒤 칸의 캐릭터는 가려짐). 없으면 판을 그리지 않는다. **ADR-119(T52)로 세 템플릿 모두 152,0,176,66(위쪽 외벽 앞 가운데, 전광판 x362와 안 겹침)**이고 depth = 슬롯 아래 y + 0.5(외벽 그림 depth 64보다 앞, 보도의 캐릭터·말풍선보다 뒤). 판은 외벽에 걸린 모양이라 **충돌이 없다**(옛 기둥 밑동 `PLACE_SIGN_BASE_TILES` 제거, 9열·15열 8행은 걸을 수 있음). 슬롯 좌표는 맵 오브젝트가 유일한 출처이고 클라이언트는 `parseMapFeatures`로 읽는다(코드에 박지 않음; 세 빌더의 `PLACE_SIGN_RECT`가 같아야 하며 서버·클라이언트 테스트가 확인). 판 최대 높이는 슬롯 높이(66)이며 넘으면 띠·영문을 뺀다.
    - **변형(ADR-100, R9):** `station_cross`는 변형 0~5. 변형 0 = `gangnam_plaza.json`, n≥1 = `maps/station_cross_v{n}.json`(생성: `tools/gen_placeholder_assets.py`, 표: `tools/map_variants.py`). 변형끼리 바닥·decor 타일 레이어와 모든 연출 오브젝트(`spawn`·`board`·`prop_stand`·`billboard`·`bus_lane`·`crosswalk`·`taxi_bay`·`place_sign`·`taxi`·`taxi_sign`)가 같고, `decor_image`(`street_row_v{n}`·`foot_strip_v{n}` 외벽 그림, 가로수·화분·벤치·자판기·자전거 거치대)와 그 밑동 `collision`만 다르다. 서버는 `RoomHub`가 장소의 (template, variant)로 맵을 고르고(`template_map_path`), 시작 때 쓰이는 모든 맵을 읽어 `check_common_rules`(스폰끼리·board·거치대·벤치 앞 칸 도달)를 확인한다. `GET /api/places`와 `welcome.place`에 `template`·`variant`(선택, 없으면 0)가 있고 클라이언트 `PlazaScene.showMapFor`가 장소 선택 때 그 맵·거리 그림을 지연 로드해 decor 그림·충돌 격자·벤치만 교체한다.
    - 맵 URL: `assets/manifest.ts`의 `mapUrl(template, variant)`·`mapKey(template, variant)` (템플릿 3종 `station_cross`·`alley_market`·`riverside_park`; 맵 파일이 있는 것은 `station_cross` 변형 0~5와 `alley_market` 변형 0~2(`alley_market_v{n}.json`, 변형 0도 `_v0`)와 `riverside_park` 변형 0~2(`riverside_park_v{n}.json`, 변형 0도 `_v0`, R14)이다. 알 수 없는 템플릿은 `gangnam_plaza.json`을 쓴다. 서버 `template_map_path`도 같은 규칙).
    - **지하 승강장(R18, ADR-123):** 템플릿 `subway_platform`(변형 0, `subway_platform_v0.json`)이 역 424곳(서울 307 + 경기 12시 117, R19·ADR-124)에 쓰인다. 경기 역의 `region`은 소속 시 코드(`GG_SUWON` 등)라 새 기상청 지역이 늘지 않는다. `places`에 선택 필드 `aliases`. `entrance_sign` 오브젝트(출입구 안내판 자리)와 `place_sign` 슬롯이 넓다. 클라이언트는 입장 때 마젠타 키를 노선색으로 바꾸고 실내 모드(비·눈 없음, 밤 톤 14%)를 켠다.
    - **`alley_market` 맵(R12, ADR-109·110):** 30x20, 타일셋만 `alley_tiles`(`tiles/alley_tiles.png` 7타일: 0~2 모래 돌포장·3~5 시멘트 블록·6 배수로, gid = index+1)이고 맵 JSON의 `tilesets[0].name`이 `alley_tiles`다. **`bus_lane`·`crosswalk`·`taxi_bay` 오브젝트와 `taxi`·`taxi_sign`·`traffic_light`·`bus_stop` decor가 없다 → 버스·택시·신호등이 나오지 않는다**(ADR-088). 스폰 8곳·`board`·`prop_stand` 6·`billboard`·`place_sign`(슬롯·base 충돌 2칸 포함)은 강남과 같은 좌표다(서버 테스트가 고정). decor_image: `alley_row_v{n}`(하늘+외벽 줄, 4행 충돌)·`alley_foot_strip`·`alley_walls`(좌·우·아래 담장 480x256, 바닥 depth 2, 충돌은 가장자리 칸이 이미 막힘)·소품 `alley_{pole,stall_red,stall_green,stall_blue,cart,crates,pot,pot_row,stool}`과 기존 `streetlight`·`bench`·`vending`·`postbox`·`trash_bin`·`bike_rack`·`street_tree`. 변형 3개(`ALLEY_MARKET_VARIANTS`)는 외벽 줄 순서·시장 좌판 순서·소품 배치만 다르고 바닥 레이어와 연출 오브젝트는 같다. 생성: `tools/build_alley_market.py`.
    - **`riverside_park` 맵(R14, ADR-112·113):** 30x20, 타일셋 `park_tiles`(`tiles/park_tiles.png` 22타일, gid = index+1, 이름순). `alley_market`과 같은 구조로 **차도 연출 오브젝트·택시·신호등·정류장이 없다**(ADR-088). 스폰 8·`board`·`prop_stand` 6·`billboard`·`place_sign`(슬롯·base 충돌 2칸)은 강남과 같은 좌표(서버 테스트 고정). **원경·물(0~3행)·강둑(4행)·좌우·아래 가장자리 칸이 통행 불가**이고 5행 잔디부터 걷는다(자전거길 9~10행은 건넘). decor_image: `park_far_v{n}`(원경 480x64)·`park_bank`(강둑 띠)·바닥에 깔리는 그림(`park_mark_*`·`park_blanket`, depth 2, 충돌 없음)·나무(48x64, 줄기 가운데 1칸만 충돌)·화단·울타리·억새·운동기구·정자와 기존 가로등·벤치·자판기·우체통·쓰레기통·자전거 거치대. 변형 3개(`RIVERSIDE_PARK_VARIANTS`)는 원경·소품 배치만 다르다. 생성: `tools/build_riverside_park.py`(창문 표 `client/src/game/parkFarWindows.ts` 포함).
    - **계열 교체(R12):** 클라이언트는 맵 템플릿 계열(`familyOfPlace`: `alley_market` = alley, `riverside_park` = park, 그 밖 = station)이 바뀌면(`PlazaScene.showMapFor`) 새 타일셋(`tiles_alley`·`tiles_park`, 지연 로드)으로 바닥·decor 타일 레이어를 다시 만들고 `Traffic`·`TaxiStand`를 `destroy()` 후 새 맵의 연출 오브젝트로 다시 만든다(차도 오브젝트가 없으면 버스·택시가 생기지 않는다). 같은 계열 안 변형 교체는 그림·충돌·벤치만 갈아 끼우는 옛 방식 그대로다.
- 플레이어끼리는 겹칠 수 있다(플레이어 간 충돌 없음).
- 실제 에셋으로 교체할 때는 같은 레이어·오브젝트 규칙으로 Tiled에서 맵을 다시 만든다(타일 인덱스는 에셋마다 달라지므로 맵 파일도 함께 교체).

### 4.2 화면 구성
- Phaser 게임 해상도 480x320(= 맵 30x20 x 16px). **넓은 화면(960px 이상)은 `pickViewZoom`(ADR-099)이 현황판 320px(1280px 이상일 때만 옆)·채팅줄 64px을 뺀 공간에 맞는 가장 큰 정수 배율 2·3·4배**를 골라(1366x768→2배=960x640, 1920x1080→3배=1440x960) 캔버스를 그린다. `main.ts`가 `--zoom` CSS 변수로 캔버스·채팅줄·현황판 높이를 맞추고, 창 크기가 바뀌면 150ms 디바운스 뒤 배율이 달라질 때만 `game.scale.resize`, `PlazaScene`이 `resize`에서 카메라 줌·중심을 다시 맞춘다(DOM 이름표·말풍선·전광판 라벨은 `#labels` 폭의 ResizeObserver로 따라감). 아래 960x640 설명은 2배 기준이다. `pixelArt: true`, `roundPixels: true`, `scale.mode = NONE`, `autoCenter` 미사용(정수 배율 유지, ADR-012). 카메라 스크롤 없음(맵 전체가 한 화면).
- **이동 키(ADR-099):** 방향키 + WASD(`KeyW/A/S/D` 코드, 한글 자판 ㅈ·ㅁ·ㄴ·ㅇ). 입력창 포커스·모달·IME 조합 중·Cmd/Ctrl/Alt 조합이면 WASD 무시(`ui/shortcuts.ts` `moveKeyDir`, F 예보·/ 채팅·Enter 제보와 겹치지 않음을 테스트로 고정).
- **채팅 → 제보 버튼(ADR-097):** 내가 보낸 채팅에 날씨 말(`game/chatWeather.ts` `hasWeatherWord`, 순수 규칙·부정/농담 구분 없음)이 있으면 광장 아래 가운데에 '제보로 올릴까요?' 픽셀 버튼(`#chat-report-hint`)을 8초 띄운다(본인에게만). 누르면 제보 창이 그 문장으로 채워져 열리고(사용자가 '제보하기'), 쿨다운(접수 뒤 5분, 429면 서버 값) 중이면 '제보는 m:ss 뒤에 가능해요'를 흐리게 보여 준다. 채팅은 여전히 집계하지 않는다(ADR-018).
- 페이지 레이아웃(2배 기준): 좌측 캔버스 960x640 + 우측 DOM 현황판 패널 폭 320px, 캔버스 아래 채팅 입력줄. 모달(입장·제보)과 관람 배너는 캔버스 위 오버레이.
- **좁은 화면(뷰포트 960px 미만, ADR-034):** 내부 해상도를 정수 3배(1440x960)로 그리고(`main.ts`: 480x320 x 줌, Phaser zoom 1; `PlazaScene`: 카메라 줌 = 내부 폭/480) CSS로 폭 100%에 맞춰 줄이며 `image-rendering: auto`. 960px 이상은 줌 2(960x640, `pixelated`). 이름표·말풍선 DOM은 캔버스 표시 폭/480 배율로 위치만 맞추고 글자는 줄이지 않는다(`EntityLabels`, `game/viewScale.ts`). 모달은 `position: fixed`로 화면 전체 기준. 줌은 로드 시점의 `innerWidth`로 정한다.
- 캐릭터(16x32)는 발밑 타일 기준으로 그리고 `depth = y`로 정렬한다.
- **입장 흐름(ADR-085·093):** 1단계 장소 고르기 창('어디서 만날까요?', `ui/placePicker.ts`; 검색·탭 3개·지금 사람 있는 곳·이어서 들어가기) → 2단계 현관+닉네임·캐릭터 창(맨 위에 고른 장소 이름과 '바꾸기', `ui/joinModal.ts`). `?p=<place_id>`면 1단계를 건너뛰고 그 장소의 닉네임 창(모르는 id는 1단계). 같은 탭 새로고침은 모달 없이 그 탭의 마지막 장소로 재입장(sessionStorage → localStorage `wc:lastPlace` → 링크 → 강남 순). 현황판 헤더·기상청 카드·예보 창 제목은 지금 장소의 지역 이름, 광장 안에서는 현황판 위 '장소 바꾸기' 버튼으로 1단계 창을 다시 연다(연결을 닫고 같은 세션 id 로 새 장소에 다시 `join`).

### 4.3 광장 전광판과 날씨 연출 (ADR-050·052, 클라이언트 전용·에셋 없음)
- **전광판:** 오른쪽 약국 지붕 위(월드 x362,y2, 116x36, depth 200000 — 날씨 연출보다 앞, ADR-054·064)에 `CanvasTexture`로 그린다. 5x7 숫자(2배로 확대)·8x8 아이콘(해·구름·구름많음·비·눈·체감 온도계)은 `game/billboard.ts`가 코드로 정의한 비트맵이며 외부 폰트·이미지 없음. 한 화면에 `[하늘/강수 아이콘] 기온°(노랑)  [온도계] 체감°(하늘색 #6fd8ff)`를 고정 표시한다(번갈아 바꾸지 않음, ADR-064). 체감이 반올림 기온과 같거나 없으면 기온만 가운데, `kma` 없음·`stale`·기온 null이면 `--°`. 현황판 기상청 카드의 '체감'도 같은 하늘색. 숫자 아래 글자 라벨 `기온`·`체감온도`(ADR-068·072)는 도트가 아니라 전광판 테두리 안쪽 아래 띠에 얹는 `#labels` 위 DOM 오버레이(`ui/billboardLabels.ts`, 갈무리 폰트·숫자와 같은 색, 위치는 화면 배율에 맞추고 글자는 8~11px)이며 체감이 같아 기온만 보이면 `기온`만, `--°`이면 없다. 기상청 카드도 `기온`/`체감온도` 글자를 쓴다. 전광판(사방 4px 여유)을 누르면 시간대별 예보 창(ADR-053)이 열린다.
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

### 4.4 장소 이름판 (R7, ADR-086 개정·ADR-094, 클라이언트 전용·에셋 없음)
- **구성:** `game/placeSign.ts`(순수 레이아웃 — `layoutPlaceSign(info, measure)` → `{w,h,ops}`, ops는 `plate`·`rect`·`text` 명령, 글자 너비는 주입받은 측정 함수) · `game/placeSignDraw.ts`(Galmuri11 11px/22px로 칠하고 글자 알파를 ≥128 기준으로 이진화해 도트로 만듦, `waitForSignFont`) · `game/placeSignView.ts`(`PlaceSignView.set(info|null)`: CanvasTexture→Phaser 이미지, 슬롯 아래 가운데) · `game/placeSignDemo.ts`(`?signdemo=<키>` 최악 값 데모, 이때만 `window.__setSign(키)`와 입장 창 숨김 CSS가 생김).
- **데이터 `PlaceSignInfo`:** `{type:'station'|'gu'|'city', text, en?, lines?: string[](노선 키, 대표 노선 먼저), prev?, next?, livingArea?, group?}`. `placeSignInfoOf(장소, 지역표)`가 장소 목록 항목(+ 서버가 줄 수 있는 `sign`)에서 만든다. 장소 정보가 없으면 `DEFAULT_PLACE_SIGN`(강남구).
- **구·시 판(ADR-103):** 파란 도로 표지판(폭 128 고정, ADR-119로 기둥 없이 외벽에 걸림, 한글 22px+로마자 11px, `sign.en`은 regions.json). 밤에는 `PlaceSignView.setNight(TodFx.light)`가 밝은 반사 덧그림을 어둠 위(depth 99_994)에 얹는다.
- **PlazaScene:** 맵에 `place_sign`이 있으면 `PlaceSignView`를 만들어 강남구 판(또는 데모 값)을 걸고, 씬 이벤트 `place-changed`(R8)를 들으면 `setPlaceSign(placeSignInfoOf(...))`로 바꾼다.
- **역 판:** 판 폭 144 → 176, 한글 이름 22px 고정, 이름 2줄·칩 아랫줄·영문 2줄/생략 규칙, 노선 칩 13px(`LINE_STYLES` 표 — 공식 표기 대조 필요)·최대 3 + `+N`, 판 안 아래 이전/다음 역 띠. **구·시 판:** 폭 96/112/144/176, 색은 `ui/regionPalette.ts`(고르기 화면과 같은 정본), '서울특별시'/'경기도'.
- **그리기 주의:** 글자 기준선은 `alphabetic`을 정수 칸에 맞춘다(`top`은 갈무리 잉크가 0.7px 위로 삐져나와 윗줄이 잘림). 영문 줄 간격 12px.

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
| `POST /api/reports` | 헤더 `X-Session-Id`, body `{"nickname": str(1~10), "location_hint": str(0~30, 기본 ""), "text": str(1~120), "place_id": str(선택, 기본 `gu-gangnam`)}` | **`202 {"job_id": str(32), "position": int}`**(큐 접수, 제보 워커가 살아 있을 때, ADR-175) 또는 `201 {"report_id": int, "result": WeatherReportHarnessOutput, "is_fallback": bool, "reward": …}`(웹이 바로 처리: 워커 없음·Redis 오류·큐 24건 이상) / `429 {"detail":"cooldown","retry_after_seconds": int}` (ADR-019) / `422` 입력 오류·금칙어 |
| `GET /api/reports/jobs/{job_id}` | 헤더 `X-Session-Id` | `200 {"status":"pending"}` / `{"status":"failed"}` / `{"status":"done", "report_id", "result", "is_fallback", "reward"}`. 제보한 본인 세션만 — 다른 세션·없는 번호·보관(10분) 지남은 `404 job_not_found`, Redis 오류는 `503`. WS `report_result` 를 놓쳤을 때의 폴링 경로(ADR-175) |
| `GET /api/board?region=` | 쿼리 `region`(지역 코드, 생략=`SEOUL_GANGNAM`, 모르는 값 `422 invalid_region`) | `200 BoardSnapshot` + 읽기 전용 `player_count`(**그 지역 모든 방**의 플레이어 수 합계, 관람자 제외)·`capacity`(방 하나의 정원) — 입장 모달 '현관' 표시용(ADR-070). 두 필드는 REST에만 있고 WS의 `board`에는 없다 |
| `GET /api/places` | - | `200 {regions:[{code, label, group:"seoul"\|"gyeonggi", living_area, center:[위도, 경도]}], places:[{id, kind:"gu"\|"city"\|"station"\|"office", region, label, template?, variant?, sign?, aliases?, lat?, lon?, office_group?}]}` — 장소 고르기(검색·탭)용 정적 목록. 기상청 격자는 싣지 않고, `center`(구청·시청 대략 좌표, ADR-101)는 클라이언트가 일출·일몰 계산에만 쓴다. `Cache-Control: public, max-age=300`. **gzip(R19, ADR-126):** 역 424곳으로 응답이 약 148KB(들여쓰기 없는 JSON)라 `app.main`이 Starlette `GZipMiddleware`(`minimum_size=1000`, `compresslevel=6`, 새 패키지 없음)를 전역으로 켜서 `Accept-Encoding: gzip`이면 약 19.6KB로 보낸다(실측). 이미지·오디오·`text/event-stream`은 Starlette 기본 제외, WebSocket(`/ws/room`)은 `scope.type != http`라 그대로 통과, 정적 파일은 JS·CSS·JSON만 줄고 `Cache-Control`은 유지된다. 클라이언트는 실패하거나 비어 있으면 '강남구 하나'짜리 표로 간주(구버전 서버 호환, ADR-093). **오피스 지구(T65, ADR-140):** `kind:"office"` 16곳만 `lat`·`lon`('내 위치로' 계산용)·`office_group`(`core`·`it`·`media`·`gyeonggi`)을 싣는다(`response_model_exclude_unset`) |
| `GET /api/places/summary` | - | `200 {generated_at, places:[{id, player_count}], regions:[{code, dominant_mood, player_count}]}` — 입장 화면용. 사람이 있는 장소(인원 많은 순)와, 사람이 있거나 최근 60분 분위기가 있는 지역. **기상청 값은 싣지 않는다**(호출량 보호). `PLACES_SUMMARY_CACHE_SECONDS`(30초) 캐시(ADR-091) |
| `GET /api/diary?region=` | 쿼리 `region`(생략=`SEOUL_GANGNAM`, 모르는 값 `422 invalid_region`) | `200 {region_code, date(KST), current_slot, flow:[{slots, mood, keyword, count, faint}], generated_at}` — 정보 패널 '오늘의 체감 기록'(ADR-131 4단계, T61). 한국 시각 오늘 0시~지금 제보를 SQLite(`reports`, 7일 보관)에서 그 지역(역 장소는 소속 구·시 `region_code`)만 읽는다. 폴백·`safety_flag`·`UNCLEAR` 무드 제외. 시간대 새벽 0~6·아침 6~11·낮 11~17·저녁 17~21·밤 21~24(키 `DAWN`·`MORNING`·`DAY`·`EVENING`·`NIGHT`). 시간대마다 대표 무드(최다, 동률은 최근)와 그 무드 제보의 대표 단어 1개(금칙어 재검사). **바로 이어진 시간대의 같은 무드는 한 그룹으로 합친다**(`slots`가 여러 개, 사이에 빈 시간대가 있으면 안 합침, 단어는 건수 많은 시간대 것). `faint`=그룹 제보 1건(표본 적음: 보이되 흐리게). 빈 날은 `flow: []`. `BoardSnapshot`(WS 방송·서명)은 건드리지 않는 별도 경로이고 지역별 `DIARY_CACHE_SECONDS`(45초) 메모리 캐시라 부하가 가볍다. 기상청 호출 없음. 순수 로직 `app/diary.py` |

**건의함 API (T53, ADR-121, `server/app/api/feedback.py`).** 경로는 `/api/feedback`이다(`/api/board`는 위 현황판이 이미 쓴다). 모든 응답은 JSON, 해시 열은 응답에 나가지 않는다.
| Method / Path | 요청 | 응답 |
|---|---|---|
| `GET /api/feedback` | 쿼리 `before=<id>`·`limit`(1~50, 기본 20)·`category`·`status` | `200 {posts:[Post], has_more, admin}`. 최신순. 숨긴 글은 관리자에게만 |
| `GET /api/feedback/{id}` | - | `200 {post, comments:[Comment], admin}` (댓글은 평면 목록, `parent_id`로 1단계 묶음). 숨긴 글은 일반 방문자에게 404 |
| `POST /api/feedback` | `{category, title(1~40), body(1~500), nickname(0~10), password(숫자 4자리), is_secret?(기본 false)}` | `201 {post}` (Post 에 `is_secret`·`locked` 추가) |
| `PUT /api/feedback/{id}` / `POST /api/feedback/{id}/delete` | `{category,title,body,password}` / `{password}` | 수정은 `{post}`, 삭제는 `{ok}`. 삭제는 내용을 비우고 `deleted=true`('삭제된 글입니다'), 댓글은 남는다 |
| `POST /api/feedback/{id}/unlock` | `{password}` (본문으로만) | `200 {post, comments, admin}`. 비밀글(ADR-164)을 글 비밀번호로 연다. 틀리면 `403`, 시도 제한 공유(429). 관리자는 통과. 비밀글은 권한 없는 응답(목록·상세)에 `title/body/nickname` 빈 값·`comments: []`·`locked: true` 만 싣는다 |
| `POST /api/feedback/{id}/like` | - | `{liked, likes}`. 같은 접속은 1표, 다시 누르면 취소. 비밀글은 `403 secret_no_like` |
| `POST /api/feedback/{id}/comments` | `{body(1~200), nickname, password, parent_id?, post_password?}` | `201 {comment}`. 비밀글은 관리자 또는 `post_password` 로 글 비밀번호를 낸 사람만(`403 secret_locked`). 대댓글은 같은 글의 최상위 댓글에만(아니면 `422 invalid_parent`) |
| `PUT /api/feedback/comments/{cid}` / `POST /api/feedback/comments/{cid}/delete` | `{body,password}` / `{password}` | 글과 같음 |
| `PUT /api/feedback/{id}/status` | 관리자. `{status: received\|reviewing\|done\|hold}` | `{status}` |
| `PUT /api/feedback/{id}/hidden` / `PUT /api/feedback/comments/{cid}/hidden` | 관리자. `{hidden: bool}` | `{hidden}`. 숨긴 댓글은 일반 방문자에게 자리만 남는다(본문·닉네임 빈 값, 대댓글 구조 유지) |
- **분류 키:** `feature`(기능 제안)·`inconvenience`(불편해요)·`bug`·`design`·`other`.
- **오류:** `422` `banned_title|body|nickname`·`reserved_nickname`('관리자'·'운영자'·'운영진'·'admin' 포함 닉네임)·`invalid_nickname`('#')·`invalid_parent`, `403 wrong_password|invalid_admin|admin_only`, `404 not_found`, `409 deleted`, `429 rate_limited|too_many_attempts`(+`retry_after_seconds`·`Retry-After`).
- **접속 구분:** `CF-Connecting-IP`(없으면 소켓 주소)를 서버 비밀값으로 HMAC-SHA256한 앞 16자만 쓴다. IP 원본은 저장·로그하지 않는다. 도배(글·댓글 각각 같은 접속 1분 1개·하루 20개)·공감 중복·틀린 시도 제한에만 쓴다. 제한 카운터는 프로세스 메모리(재시작하면 초기화), 공감·작성자 해시는 SQLite.
- **비밀번호:** 숫자 4자리를 `PBKDF2-HMAC-SHA256(5만 회, 무작위 솔트 16바이트 + 서버 후추)`로만 저장. 틀린 시도는 (글/댓글 × 접속)당 1시간 5회, 넘으면 맞는 번호여도 429. 지워진 글·댓글은 수정·삭제 불가.
- **관리자:** `.env`의 `BOARD_ADMIN_TOKEN`(별칭 `WC_BOARD_ADMIN_TOKEN`, 32자 미만이면 기능 끔)을 요청 헤더 `X-Board-Key`로 받아 `hmac.compare_digest`로 비교. 틀린 값은 접속당 1시간 5회(`403 invalid_admin`, 넘으면 `429`). 토큰이 꺼져 있으면 헤더를 무시하고 관리자 API는 모두 `403 admin_only`. 관리자의 글·댓글에는 `is_admin=true`('(관리자)' 배지)이고 닉네임 제한을 받지 않는다.
- **금칙어·마스킹:** 제보와 같은 `moderation.filter.is_allowed`(제목·본문·댓글·닉네임)로 거절하고, 통과한 글은 `harness.preprocess.mask_pii`로 전화번호·상세 주소를 `***`로 바꿔 저장한다. 거절(422)은 도배 한도를 쓰지 않는다.
- **테이블(`server/app/store/feedback_repo.py`, 제보와 같은 SQLite 파일, 별도 연결):** `feedback_posts(id, category, title, body, nickname, is_admin, status, hidden, deleted, pw_salt, pw_hash, author_hash, created_at, updated_at, is_secret)`, `feedback_comments(id, post_id, parent_id, body, nickname, is_admin, hidden, deleted, pw_salt, pw_hash, author_hash, created_at, updated_at)`, `feedback_likes(post_id, voter_hash, PK 둘)`. 제보 보관 기간 삭제(ADR-026)는 건의함에 적용하지 않는다.
- **페이지:** `/board`는 Vite 다중 페이지 `client/board.html`(Phaser 없음, `client/src/board/`). 운영은 `static.py`가 `/about`처럼 `/board`·`/board/`를 no-cache로 연결하고, dev는 vite `page-routes` 미들웨어가 한다. 관리자 키는 `/board#key=<값>` → localStorage(`wc-board-key`) 저장 후 `history.replaceState`로 주소에서 제거, 이후 모든 요청에 `X-Board-Key`를 붙인다(틀린 키는 지움). 모든 사용자 문자열은 `textContent`로만 넣는다.

처리 순서(`POST /api/reports`): 입력 검증 → 금칙어(닉네임·본문·위치 힌트) → 쿨다운 확인·설정 → 하네스 → SQLite 저장 → (폴백·`safety_flag`가 아니면) Redis 집계 → `BoardSnapshot` → `report_added` 브로드캐스트. 422가 나면 쿨다운을 소모하지 않는다. 하네스가 폴백이어도 쿨다운은 소모된다. **ADR-175부터** 쿨다운 뒤 '하네스 → 저장 → 집계 → 방송'은 제보 워커가 살아 있으면 큐(202)로 넘어가 워커가 처리하고, 없으면 지금까지처럼 웹이 직접 처리한다(아래 '제보 비동기 처리').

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
  "gap_counts": {"COLDER_THAN_FORECAST": 3, "MATCHES_FORECAST": 1},
  "dominant_gap": "COLDER_THAN_FORECAST",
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
- `gap_counts`·`dominant_gap`(ADR-131 3단계): 같은 60분 윈도우의 `forecast_gap` 원값별 제보 수와 뚜렷한 다수 의견. 이벤트는 Redis `wc:r:{region}:gap:events`(무드와 같은 방식)에 쌓고, 폴백·`safety_flag`·`UNCLEAR` 무드 제보는 넣지 않는다. 의견은 4묶음(더 추움=MUCH_COLDER+COLDER·비슷함·더 더움/습함·예상 못한 비바람)으로 세며, **표본 2건 이상 + 단독 최다가 전체의 50% 이상**일 때만 `dominant_gap`이 그 값이고 아니면 `"UNCLEAR"`(동률 포함). 더 추움 묶음에서 MUCH_COLDER가 절반 이상이면 `MUCH_COLDER_THAN_FORECAST`(강도), 아니면 `COLDER_THAN_FORECAST`. 추가 필드뿐이라 구버전 클라이언트는 무시하고, 구버전 서버에는 없을 수 있다(클라이언트는 선택 필드). 바뀌면 `board_updated`를 보낸다. 순수 판정은 `aggregator.dominant_gap_of`.
- 시각은 서버 UTC epoch 초로 계산하고, 응답은 ISO8601 UTC 문자열.

### 5.3 WebSocket `GET /ws/room`
모든 메시지는 `{"type": str, ...}` JSON. 좌표는 타일 좌표(정수). 브로드캐스트는 player와 관람자 **모든 연결**에 보낸다.

클라이언트 → 서버
| type | 필드 | 규칙 |
|---|---|---|
| `join` | `session_id`, `nickname`, `character`(`"m"`\|`"f"`, 선택), `color`(0~7 정수, 선택), `place_id`(선택, 없으면 `gu-gangnam`) | 연결 후 첫 메시지여야 함. 역할은 서버가 정원으로 결정. `character`는 캐릭터 종류(남·여, ADR-041): 허용값 외·누락은 `m`. `color`는 옷 색(ADR-047): 범위 밖·누락은 null=클라이언트가 닉네임 태그로 자동(ADR-035). 같은 `session_id` 재접속은 서버가 가진 현재 외형을 유지 | **장소(ADR-091):** 모르는 `place_id`는 `error invalid_place`(연결 유지, 다시 `join` 가능). 같은 `session_id`가 다른 장소 방에 `join`하면 이전 방에서 자동 퇴장(이전 연결엔 `error replaced`). 전 방 합계 접속이 `TOTAL_CONNECTION_CAP`을 넘으면 `error server_busy` 후 종료(이미 접속 중인 session 재접속은 제외).
| `sit` | `sitting`(bool, 기본 true) | 벤치에 앉기/일어나기(ADR-048). 앉기는 서버가 플레이어의 **현재 칸 바로 위가 벤치 밑동 칸**인지(`Tilemap.can_sit_at`)와 같은 칸에 이미 앉은 사람이 없는지 검증한다(칸마다 1명, 4칸 벤치·정류장은 4명). 실패하면 본인에게 `sit_rejected`. 관람자는 `invalid_message`. 앉으면 `dir`은 `down` |
| `appearance` | `kind`(`"m"`\|`"f"`), `color`(0~7 정수) | 입장 후 외형 변경(ADR-047). 값이 잘못되면 조용히 무시. 1초에 1회(`APPEARANCE_MIN_INTERVAL_MS`), 초과 시 `appearance_rejected`. 관람자도 보낼 수 있고 승격 때 반영 |
| `move` | `x`, `y` | player만. 현재 위치에서 상하좌우 인접 1칸, 맵 안, 통과 가능 타일. 속도 제한은 평균 100ms당 1칸이며 몰림은 `MOVE_BURST_MS`(500ms)까지 허용(ADR-135, 지연으로 뭉쳐 도착해도 통과). 선택 `epoch`: 클라이언트가 마지막으로 받은 `move_rejected.epoch`(입장 때 0). 서버 epoch와 다르면 그 이동은 응답 없이 버린다(ADR-016·135) |
| `chat` | `text`(앞뒤 공백 제거 후 1~40자) | player만, 1초 1회, 금칙어 필터 (ADR-018) |
| `promote` | - | 관람자만. 빈자리 있으면 선착순 전환 (ADR-008) |

서버 → 클라이언트
| type | 필드 | 비고 |
|---|---|---|
| `welcome` | `you: {session_id, nickname, role, character}`, `players: [Player]`, `board: BoardSnapshot`, `capacity: int`, `player_count: int`, `recent_chat: [ChatEntry]`, `place: {id, label, kind, region}`(ADR-091) | `Player = {session_id, nickname, x, y, dir, character, color, sitting}`(`sitting` = 벤치에 앉은 상태, ADR-048 — 스냅샷·재접속·외형 변경(`player_updated`)에도 유지, 이동하면 서버가 false로 되돌린다; `character` = `m`·`f`, `color` = 0~7 또는 null — null이면 클라이언트가 닉네임 태그로 색 변형을 정함). `role`이 `player`면 `players`에 본인 포함 |
| `player_joined` | `player: Player` | 입장 또는 관람자 전환 시 |
| `player_updated` | `player: Player` | 외형 변경 알림(ADR-047). player는 방 전체에, 관람자는 본인에게만. 클라이언트는 위치·이동 상태를 유지한 채 텍스처·애니메이션만 교체 |
| `player_sat` | `session_id`, `sitting`, `x`, `y`, `dir` | 앉기/일어나기 알림(ADR-048). 방 전체에 전송. 논리 칸(x,y)은 벤치 바로 아래 칸 그대로이고 그림만 좌석 위치로 올린다 |
| `sit_rejected` | `reason: "no_bench"\|"taken"` | 본인에게만 |
| `appearance_rejected` | `reason: "rate_limited"` | 본인에게만 |
| `player_left` | `session_id` | 퇴장 시 (관람자 퇴장은 알리지 않음) |
| `player_moved` | `session_id`, `x`, `y`, `dir` | `dir`은 서버가 이동 방향으로 계산: `up`\|`down`\|`left`\|`right`. 본인에게도 보냄. 앉아 있던 플레이어의 이동이면 이 메시지가 곧 일어서기(별도 `player_sat` 없음, ADR-048) |
| `move_rejected` | `x`, `y`, `dir`, `epoch` | 서버가 확정한 현재 위치. 본인에게만. 거부마다 `epoch`가 1씩 오른다. 클라이언트는 자기 epoch보다 큰 거부만 적용한다(`game/moveSync.ts`, ADR-135·136) |
| `chat` | `session_id`, `nickname`, `text` | 필터 통과 후 브로드캐스트 |
| `chat_rejected` | `reason: "banned"\|"rate_limited"\|"spectator"\|"invalid"` | 본인에게만 |
| `capacity` | `player_count`, `capacity`, `seat_available: bool` | player 수가 바뀔 때 브로드캐스트 |
| `promoted` | `you: {...}`, `player: Player` | 관람자 → player 전환 성공(본인). 다른 연결에는 `player_joined` |
| `promote_rejected` | `reason: "full"\|"not_spectator"` | 본인에게만 |
| `report_added` | `report: RecentReport`, `board: BoardSnapshot` | 집계 대상 제보가 처리되면 브로드캐스트 (폴백·`safety_flag` 제보는 보내지 않음) |
| `report_result` | `job_id`, `result`, `is_fallback`, `reward`, `report_id` (정리 실패면 `job_id`, `error:"failed"`) | **제보자 본인 연결에만**(ADR-175). 비동기(202) 제보의 처리 결과 |
| `board_updated` | `board: BoardSnapshot` | 60초 주기 재계산에서 `active_props`·`top_keywords`·`dominant_mood`가 바뀌었을 때 |
| `error` | `code`, `message` | `join_required`, `invalid_message`, `invalid_session`, `invalid_nickname`, `room_full`(관람자 정원도 초과 → 전송 후 연결 종료), `replaced`(같은 세션의 새 연결이 들어와 이 연결을 종료) |

- 채팅 기록(ADR-051, T26): `chat` 브로드캐스트에 `ts`(ISO8601 UTC)가 추가되었다. 서버는 검증을 통과한 채팅만 최근 100개(ADR-069, 기존 30)·30분 동안 메모리 링버퍼(`RoomManager._chat_log`, DB·Redis 저장 없음, 재시작 시 소실)에 보관하고, `welcome.recent_chat`에 오래된 것부터 `ChatEntry = {ts, session_id, nickname(표시 이름), text}`로 담아 보낸다. 퇴장한 사람의 글도 닉네임으로 남는다. 입장·제보 알림 줄은 서버가 따로 저장하지 않고 클라이언트가 기존 `player_joined`·`report_added`로 만들어 기록 창에 붙인다(재입장 시 알림 줄은 사라짐). 클라이언트는 최대 100줄을 보관하고 입장(재입장) 시 스냅샷으로 통째로 다시 채운다. 순수 로직은 `client/src/ui/chatLogModel.ts`, DOM은 `ui/chatLog.ts`.
- 구현 메모(T5): `capacity`·`player_joined`는 입장·승격한 본인을 제외한 연결에 보낸다(본인은 `welcome`/`promoted`로 받음). 관람자의 `move`는 `error invalid_message`. `BOARD_REFRESH_SECONDS=0`이면 주기 작업을 끈다(테스트용). `report_added`로 이미 보낸 보드는 `board_updated` 비교 기준에 반영된다.
- 같은 `session_id`로 다시 접속하면 이전 연결에 `error replaced`를 보내고 닫은 뒤, 새 연결이 그 자리(역할·위치)를 이어받는다.
- 잘못된 JSON이나 알 수 없는 `type`은 `error invalid_message`로 응답하고 연결은 유지한다.
- 꾸미기 옷차림 `outfit`(ADR-073, **서버 지원 2026-12-10**): `join`·`appearance`에 선택 필드 `outfit: {hair, top, bottom, hat, face, bag}`(`face`=안경, T84·ADR-170, `hair`=헤어스타일, T86·ADR-171 — 옛 클라이언트·저장값에는 없으며 서버·클라이언트 모두 `null`(기본 머리)로 채운다. `hair`는 옷 레이어가 아니라 **몸 시트 통째 교체**라 클라이언트가 `characters/<키>/`를 지연 로드한다. 성별이 안 맞는 스타일은 `normalize_outfit`이 `null`, 초대 방은 익명이라 정장 덮어쓰기에 `hair`도 `null`)(옷 키 문자열, 기본 옷·없음은 `null`)을 싣는다. 서버(`server/app/room/wardrobe.py` `normalize_outfit`)는 허용 목록(`WARDROBE_ASSETS`: 키→부위·성별, 에셋 폴더와 테스트로 동기)으로 **칸마다** 검증한다 — 모르는 키·부위 불일치·다른 성별 옷·잘못된 형식·**기간 밖 겨울 한정 옷**(`WINTER_ONLY`, 한국 시각 12/1~1/15 밖, T62)은 그 칸만 `null`(메시지 전체는 거부하지 않음). `Player.outfit`(항상 6칸 객체)을 `welcome.players`·`player_joined`·`player_updated`·`promoted.player`에 싣고, 같은 방에만 간다(관람자 변경은 본인에게만, 재접속은 서버가 가진 값 유지). `appearance`에서 `outfit`이 **없으면 기존 값 유지**(구버전 호환)하되 성별이 바뀌면 그 성별에 없는 옷은 `null`로 빠진다. `join`에 `outfit`이 없으면 전부 `null`. 클라이언트는 서버가 보낸 값을 따르고(내 것 포함, 빠르게 바꾸는 동안은 전송 대기 중이면 로컬 값 유지), 필드가 없으면 가진 값을 유지한다. 클라이언트는 `appearance`를 1.1초 간격으로 마지막 값만 보낸다(서버 1초 1회 제한). 옷 목록·키·에셋 규칙은 `docs/09-wardrobe.md`·`docs/06-assets-2d.md`.

### 5.3.1 다중 방·지역별 집계 (ADR-091, `server/app/room/hub.py`)

- **`RoomHub`**(`app.state.hub`): 장소 id → `RoomManager`. 처음 `join` 때 만들고(맵은 장소 `template`→`template_map_path()` 한 곳, 지금은 전부 `MAP_PATH`), 비고 나서 `ROOM_IDLE_REAP_SECONDS`가 지나면 지운다(채팅 기록도 함께 사라짐). 강남 광장(`gu-gangnam`)은 항상 유지하며 `app.state.room`이 그 방이다.
- **지역 방송:** `POST /api/reports`의 `report_added`는 `hub.broadcast_region(region, msg)`로 **그 지역의 살아 있는 모든 방**에 간다. 60초 보드 재계산은 사람이 있는 방의 지역만, 지역당 1회 계산해 그 지역 방들에 반영한다(`hub.refresh_boards`, `RoomManager.apply_board`). 기상청 실황이 처음 생기거나 바뀌면(`KmaHub.on_update`) 60초를 기다리지 않고 그 격자를 쓰는 지역에 `hub.refresh_region`이 같은 방식으로 즉시 반영한다(ADR-104).
- **SQLite `reports`:** `region_code TEXT NOT NULL DEFAULT 'SEOUL_GANGNAM'`, `place_id TEXT` + 인덱스 `idx_reports_region(region_code, created_at)`. 기동 때 옛 DB에 `ALTER TABLE … ADD COLUMN`(열이 있으면 건너뜀, 멱등). `recent_reports(limit, region)`.
- **Redis 키:** `wc:r:{region}:kw:events`·`wc:r:{region}:mood:events`·`wc:r:{region}:prop:{PROP}`(TTL 60분+5분). 쿨다운 `wc:cooldown:{sid}`는 전 지역 공통(그대로). 기동 시 1회 옛 키(`wc:kw:events`·`wc:mood:events`·`wc:prop:*`)를 강남 키로 `RENAME`(새 키가 이미 있으면 건너뜀, TTL 유지).
- **기상청 연결부:** 보드·하네스 호출은 `app.state.kma_for(region_code) -> KmaSnapshot | None`(= `KmaHub.current`)만 쓴다. `app.state.kma`는 `KmaHub`(꺼져 있으면 `None`). 방 입장(`RoomHub.join`)·제보(쿨다운 통과 뒤)·60초 보드 재계산 때 사람이 있는 지역에 `touch(region)`을 불러 그 격자를 수집 대상으로 깨운다(`app.state.touch_region`).
- 하네스 호출은 `api/reports.py::_call_harness` 한 곳에 모았다. 강남 광장은 인자 없이(옛 동작), 강남의 다른 장소는 `place_label`, 강남 밖 지역은 `region`·`place_label`까지 넘긴다(ADR-089).

### 5.4 설정값 (`server/app/config.py`, 환경변수 `WC_` 접두사, `server/.env` 로드)
| 이름 | 기본값 | 근거 |
|---|---|---|
| `LLM_PROVIDER` | `mock` | CLAUDE.md §2. `vllm`인데 `VLLM_MODEL`이 비어 있으면 시작 시 오류 |
| `VLLM_BASE_URL` | `http://127.0.0.1:8000/v1` | ADR-004 (실값은 `.env`) |
| `VLLM_MODEL` | `""` | 미정 |
| `VLLM_TIMEOUT_SECONDS` | `8` | |
| `VLLM_MAX_CONCURRENCY` | `8` | ADR-036. vLLM 동시 호출 상한(`--max-num-seqs`와 같게) |
| `VLLM_MAX_QUEUE` | `16` | ADR-036. 슬롯 대기 상한, 초과하면 즉시 폴백(`ProviderBusy`) |
| `REPORT_QUEUE_LIMIT` | `24` | ADR-175. 제보 큐 미처리(처리 중+대기) 상한. 이상이면 큐에 넣지 않고 웹이 규칙 정리기로 처리 |
| `REPORT_WORKER_ALIVE_SECONDS` | `15` | ADR-175. 워커 생존 키 TTL(워커가 1/3 주기로 갱신) |
| `WORKER_METRICS_PORT` | `9109` | ADR-175. 워커 지표 포트(127.0.0.1, 0이면 끔) |
| `ROOM_CAPACITY` | `20` | ADR-007. **방(장소) 하나**의 정원 |
| `SPECTATOR_CAPACITY` | `100` | ADR-008 |
| `TOTAL_CONNECTION_CAP` | `300` | ADR-091. 전 방 합계 동시 접속(플레이어+관람자) 상한. 초과하면 `server_busy` |
| `ROOM_IDLE_REAP_SECONDS` | `600` | ADR-091. 빈 방을 지우기까지 시간(강남 광장 방은 유지) |
| `PLACES_SUMMARY_CACHE_SECONDS` | `30` | ADR-091. `GET /api/places/summary` 캐시 |
| `DIARY_CACHE_SECONDS` | `45` | ADR-131. `GET /api/diary` 지역별 캐시 |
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
| `KMA_DAILY_CALL_BUDGET` | `8000` | ADR-090. 하루(KST) 실제 API 호출 상한. 80% 초과 시 비강남 격자 주기 2배(20분), 상한 도달 시 비강남 수집 중지(강남은 계속) |
| `KMA_ACTIVE_WINDOW_SECONDS` | `1800` | ADR-090. 비강남 격자는 마지막 `touch`(사람·제보) 후 이 시간 안일 때만 수집 |
| `KMA_MAX_CONCURRENCY` | `2` | ADR-090. 동시 기상청 호출 수 |
| `BOARD_ADMIN_TOKEN` | `""` | ADR-121. 건의함 관리자 비밀값(`WC_` 없이 `.env`의 `BOARD_ADMIN_TOKEN`도 됨). 무작위 64자(`openssl rand -hex 32`). 32자 미만·빈 값이면 관리자 기능 전부 끔. 로그·문서에 남기지 않는다 |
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
- **다중 격자 (ADR-090, `kma/hub.py`):** `KmaHub`가 격자 (nx,ny)별 `KmaService`를 관리(같은 격자 지역은 공유, 지역→격자는 `regions.get_region`, `SEOUL_GANGNAM`은 설정 `KMA_NX/NY`). API: `current(region)`·`forecast_current(region)`·`touch(region)`·`load_cache()`·`start()`·`aclose()`, 생성은 `build_kma_hub(settings, store, clock)`(꺼짐/키 없음이면 None). 강남 격자는 늘 수집, 다른 격자는 `touch` 후 30분 안일 때만 10분 주기, 처음 touch면 즉시 1회(캐시가 있으면 먼저 보임). 캐시 키 `kma:{nx}_{ny}:latest`·`:forecast`; 기동 시 옛 `kma:latest`·`kma:forecast`가 있고 강남 새 키가 없으면 옮김. 호출량은 `KmaApiProvider.on_call`(HTTP 1번=1, 예보 쪽수 포함)로 세어 Redis `kma:calls:YYYYMMDD`(KST, TTL 2일)에 저장하고 `KMA_DAILY_CALL_BUDGET`과 비교. `GET /api/kma/forecast?region=`(생략=강남, 모르는 값 422, 응답 형태 불변, 데이터 없음 응답은 `Cache-Control: no-store`·정상은 `max-age=60`). `KmaHub(on_update=cb)`: 수집·캐시 로드 뒤 실황 서명이 바뀌어 값이 생기면 `cb(grid)`(예외는 로그만), `regions_of(grid)`로 그 격자의 지역들을 얻는다(ADR-104). Mock은 격자별로 약간 다른 고정값(`MockKmaProvider.for_grid`, 강남은 기본값).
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

### 5.3.2 초대 전용 사내 익명방 (ADR-151·152, T73, `server/app/invite.py`·`api/invite.py`)

모든 상태는 서버 메모리뿐(DB·파일 없음, 재시작하면 모든 초대 방 소멸). 임시 장소 `invite:<방 id>`(kind `invite`, template `office_floor` 변형 0, 지역 = 고른 장소의 지역)로 `RoomHub`에 붙는다. `/api/places`·`/api/places/summary`·장소별/지역별 인원에는 나오지 않는다. `office_floor_v0.json` 이 없으면(T74 전) 기존 맵(강남)으로 대신한다. 정원 `INVITE_CAPACITY`=15, 관전 없음, 일반 방의 20명·관전과 무관.

**생성 `POST /api/invite`** (헤더 `X-Session-Id` UUID 필수, JSON `{place_id, hours}`)
- `place_id`: 오피스 지구 16곳 또는 구·시 37곳(kind `office|gu|city`, 역은 불가). `hours`: 1·3·12 만.
- 201: `{token, host_key, expires_at(ISO UTC), expires_in_seconds, place:{id,label,region}, capacity}`. `token`(링크용)과 `host_key`(방장 증명)는 각각 `secrets.token_urlsafe(16)`이고 **이 응답에서만** 나온다. 클라이언트는 링크 `/?invite=<token>` 으로 공유하고, `host_key` 는 만든 사람 브라우저에만 보관한다.
- 오류: 422 `invalid_place`·`invalid_hours`·(세션 헤더 오류 `invalid_session`), 429 `rate_limited`(+`retry_after_seconds`, `Retry-After`), 503 `too_many_rooms`. 422 는 한도를 소모하지 않는다.
- 한도(config): 세션당 시간당 3(`INVITE_CREATES_PER_SESSION_HOUR`), IP당 시간당 10(`INVITE_CREATES_PER_IP_HOUR`), 동시 열린 방 50(`INVITE_MAX_OPEN`).

**입장** — 기존 `join` 에 필드를 더한다: `{type:"join", session_id, nickname, character, color, invite:"<token>", host_key?:"<host_key>"}`. `invite` 가 있으면 `place_id` 는 무시. 방장 증명은 `host_key` 가 맞는 연결만(세션 id 는 다른 사람에게도 보이므로 증명에 쓰지 않는다).
- 거절은 `error` 후 연결 종료. `code`: `invite_not_found`(없는 토큰·형식 오류), `invite_expired`, `invite_closed`(방장이 닫음), `invite_kicked`(내보내진 세션), `invite_full`(정원 15 초과). 만료·종료된 토큰은 24시간 동안 사유를 기억한다(토큰 문자열만).
- `welcome` 에 `invite: {expires_at(ISO UTC), is_host}` 가 추가되고 `place` 는 `{id:"invite:…", kind:"invite", label:"<장소> 사무실", region, template:"office_floor", variant:0, report_place_id:"<고른 실제 place id>"}`. `capacity` 는 15. 남은 시간 = `expires_at` − 현재.
- **제보:** 초대 방 안에서도 `POST /api/reports` 의 `place_id` 에 `place.report_place_id` 를 보낸다(방 id `invite:…` 는 422). 제보 레코드·로그에 방 id·토큰은 남지 않고, `report_added` 는 같은 지역의 초대 방에도 방송된다.
- **정장 강제:** 입장·`appearance` 의 `outfit` 은 무시하고 서버가 정장(`wardrobe.OFFICE_SUIT`: top_suit + bottom_slacks, 성별에 없는 키는 빠짐 — 지금 여자는 하의만)으로 덮어쓴다. `player_dict.outfit`·`player_updated` 가 그 값을 싣는다. 클라이언트는 옷장을 숨긴다.

**서버 → 클라이언트 (초대 방 전용)**
| type | 필드 | 설명 |
|---|---|---|
| `invite_expiring` | `expires_at`, `seconds_left` | 만료 `INVITE_WARN_SECONDS`(300)초 전 방 전체에 1회 |
| `invite_closed` | `reason: "expired"\|"closed_by_host"` | 방 종료. 직후 서버가 연결을 끊는다. 클라이언트는 공개 광장으로 돌려보낸다 |
| `error` | `code: "invite_kicked"` | 내보내진 본인에게. 직후 연결 종료. 다른 사람에게는 평소처럼 `player_left` |

**클라이언트 → 서버 (방장 전용)**
| type | 필드 | 설명 |
|---|---|---|
| `kick` | `session_id` | 방 안의 다른 사람을 내보내고 그 세션의 재입장을 막는다(방당 최대 100명) |
| `close_room` | - | 일찍 닫기(모두에게 `invite_closed`, reason `closed_by_host`) |
방장이 아니면 `error` `code: "not_host"`, 대상이 본인·방에 없는 세션이면 `invalid_target`, 차단 목록이 가득 차면 `too_many_kicked`.

- **방장이 나가도 방은 만료까지 유지**되고 권한만 비어 있다. 같은 `host_key` 로 다시 입장하면 방장을 되찾는다(가장 단순한 쪽). 내보내기 차단은 session_id 기준이라 새 UUID 로 우회할 수 있다(익명 서비스의 한계, 허용).
- 만료 검사는 `INVITE_SWEEP_SECONDS`(10) 주기 작업이 하고, 입장 때도 시각을 직접 확인한다. 종료 때 방·대화 기록·내보내기 목록을 메모리에서 버린다.
- **로그 위생:** 대화 원문·토큰·`host_key` 는 로깅하지 않는다(로그에는 방 id 만). uvicorn 접근 로그에는 `GET /?invite=<token>` 이 남을 수 있어 `uvicorn.access` 로거에 `invite=` 값을 지우는 필터를 단다. 테스트로 고정.

- **클라이언트 (T75, ADR-160):** 규칙은 `ui/inviteModel.ts`(토큰 파싱·거절 문구·남은 시간·방장 판단·방장 키 보관), 진입 `net/inviteEntry.ts`(주소에서 즉시 제거), 화면 `ui/inviteCreate.ts`·`inviteHud.ts`·`inviteDialog.ts`. `RoomSocket` 옵션 `invite`·`hostKey`, `invite_*` 오류는 재접속 안 함. 제보는 현재 장소 id 를 `report_place_id` 로 덮어써 기존 `/api/reports` 사용.

## 시간대 연출 (ADR-101, 2026-12-10)

- `GET /api/places`의 `regions[].center = [위도, 경도]`(없으면 클라이언트가 서울 시청). 클라이언트 `game/timeOfDay.ts`가 KST 기준 그날 일출·일몰을 계산하고, `game/todFx.ts`가 화면 색 덧씌우기(depth 99,990)·밤 불빛(99,995)을 그린다. 서버 상태·WS 메시지는 바뀌지 않는다(시각은 각자 클라이언트 시계). 개발용 `?tod=`는 vite dev에서만.

## hanok_old_town 템플릿 (T68, ADR-141~143)

- 계열 `hanok`: 같은 계열 안에서는 바닥 레이어를 안 바꾸므로 변형별 바닥은 장식 `hanok_ground_v{n}`로 덮는다. 외벽 밤 불빛은 `todFx.setBuilding`의 구운 덧그림 경로(`bakedGlowKey`)로 그린다. 서버 `SEAT_DECOR`에 `bench_stone`. 스키마(`WeatherReportHarnessOutput`)·하네스 변경 없음.

### modern_cbd 템플릿 (T69)

- 맵 `modern_cbd_v{0..2}.json`(30x20), 타일 `cbd_tiles`, 외벽 `decor_cbd_wall_v{n}`, 바닥 덮개 `decor_cbd_ground_v{n}`. 클라이언트 계열 `cbd`, 야근 창 표 `cbdWindows.ts`(생성). B는 `bus_lane` + `taxi_every` 속성. 상세는 ADR-144~146.

### alley_market 을지로 변형 (T70, ADR-147~149)

- 맵 `alley_market_v3.json`(30x20)은 변형 0~2와 같은 바닥·슬롯이다. 외벽 `decor_alley_row_v3`는 밤 창 표 대신 구운 덧그림 `decor_alley_glow_v3`를 쓴다(`bakedGlowKey`, hanok과 같은 방식). 서버 `SEAT_DECOR`·클라이언트 `sit.ts`에 `eul_table`(64x32, 밑동 4칸), 밤 백열등은 `PlazaScene.refreshNightStatics`가 `EUL_TABLE_BULB`에 붙인다. 변형 3일 때만 `variantDecorNames`가 `eul_table`·`eul_crates`·`alley_glow_v3`를 더 불러온다.

### office_floor 템플릿 (T74, ADR-155~157)

초대 방 전용 맵 `maps/office_floor_v0.json`(30x20, 타일셋 `office_tiles`, decor `office_*`). 맵 오브젝트 `window`(통창)가 비·눈·밤 톤 영역(이름판·전광판 슬롯 제외)이 된다. 앉는 decor `office_seat`·`office_meet`(뒷모습, 북쪽)·`office_sofa`(정면). 뒷모습 에셋 키 `characters/{kind}_{v}_sit_n`, 옷 `wardrobe/<part>/<key>_<kind>_sit_n`, 여자 정장 `top_suit_f`.

## 제보 보상 소품·수집첩 (T80, ADR-167)

- `POST /api/reports` 요청 헤더 `X-Collection-Key`(선택, base64url 43~64자). 응답에 `reward`(없으면 null): `{status:"granted", trinket:{key,name,desc,group}, is_new, granted_today, daily_limit, owned_count, total}` 또는 `{status:"daily_done", message, granted_today, daily_limit, owned_count, total}`. 폴백·안전 플래그 제보는 null.
- `GET /api/collection`(헤더 열쇠 선택): `{catalog:[{key,name,desc,group}], owned:{key:{count,first_at}}, owned_count, total, granted_today, daily_limit}`. 모르는 열쇠·없음은 빈 수집첩(만들지 않음). 형식이 틀린 열쇠는 422.
- `GET /api/collection/code` → `{code}`(수집첩이 없으면 404, 열쇠 없으면 422). `POST /api/collection/code/new` → 새 `{code}`, 옛 코드는 즉시 무효(429 한도 있음).
- `POST /api/collection/redeem {code, key}` → `{ok:true}` / 404 invalid_code / 409 key_in_use / 422 / 429 too_many_attempts(+`Retry-After`).
- WS 클라이언트→서버: `join` 에 선택 `trinket`·`collection_key`, `{type:"trinket", trinket:key|null, collection_key}`. 서버→클라이언트: `Player.trinket: string|null`(welcome.players·player_joined·player_updated), `error trinket_not_owned`, `trinket_rejected {reason:"rate_limited"}`. 초대 방은 항상 null.
- SQLite(제보 DB 파일 공유): `trinket_collections(id,created_at)`, `trinket_keys(key_hash PK,collection_id,created_at)`, `trinket_items(collection_id,trinket_key,count,first_at)`, `trinket_grants(collection_id,ip_hash,day,trinket_key,created_at)`, `trinket_transfers(collection_id PK,ver,code_hash)`.
- 설정: `TRINKET_DAILY_LIMIT=3`, `TRINKET_DAILY_LIMIT_PER_IP=9`, `TRINKET_REDEEM_FAILS_PER_IP=5`, `TRINKET_REDEEM_FAILS_GLOBAL=100`, `TRINKET_TRANSFER_MAKES_PER_IP_HOUR=10`.

## 쪽지 (T83, ADR-168)

- **WS 클라이언트→서버:** `{type:"note_add", text, collection_key}`(서버가 아는 내 x,y 에 놓음. 클라이언트 좌표는 무시), `{type:"note_like", id, collection_key}`(토글), `{type:"note_report", id, collection_key}`. 열쇠는 수집첩 열쇠(`valid_key`), join 에도 `collection_key` 를 보내 접속 때 `note_who` 를 정한다.
- **서버→클라이언트:** welcome `notes?:[NoteInfo]`(비어 있으면 키 자체를 안 보냄), `note_added{note}`, `note_updated{id,likes,liked?}`(`liked` 는 요청한 사람에게만), `note_removed{id,reason:pushed|hidden|expired}`, `note_rejected{reason,id?}`, `note_reported{id}`, `note_news{count}`(작성자가 돌아왔을 때, count>0 일 때만). `NoteInfo{id,x,y,text,likes,mine,liked,created_at}`(작성자 정보 없음, `mine` 은 접속자별로 계산).
- **거절 이유:** unavailable(초대 방·서비스 없음), spectator, key_required, rate_limited(연결당 1초), invalid, banned, bad_tile(벽·밖·앉는 자리), tile_taken, daily_limit, not_found, own_note, limit, error.
- **규칙:** 글 40자(공백 정리 뒤)·금칙어 `is_allowed`(원문)·개인정보 `mask_pii`. 하루(KST) 3장은 열쇠 해시·IP 해시 각각(IP 는 9장) 센다. 한 장소 12장, 넘으면 가장 오래된 것부터 밀려남. 24시간 뒤 만료(서버 60초마다 청소). 공감은 사람당 1번(다시 누르면 취소), 내 쪽지는 공감·신고 불가. 신고는 서로 다른 열쇠 3명 AND 서로 다른 IP 2곳이 되면 숨김. 공감 하루 100(IP 300), 신고 하루 10(IP 30).
- **초대 방(`invite:`):** 모든 note_* 를 `unavailable` 로 거절하고 welcome 에도 싣지 않는다.
- **SQLite(제보 DB 공유):** `notes(id,place_id,x,y,text,author_hash,ip_hash,created_at,expires_at,hidden,likes_seen)`, `note_likes(note_id,who_hash,ip_hash,created_at)`, `note_reports(...)`, `note_posts(day,who_hash|ip_hash,n)`, `note_actions(day,kind,hash,n)`. 하루 한도는 별도 표라 쪽지가 지워져도 되살아나지 않는다. 해시는 `Hasher.note(key)`(수집첩 열쇠와 분리된 영역)·`Hasher.ip`.
- **설정:** `NOTE_TTL_SECONDS=86400`, `NOTE_PLACE_MAX=12`, `NOTE_DAILY_LIMIT=3`, `NOTE_DAILY_LIMIT_PER_IP=9`, `NOTE_REPORT_HIDE_COUNT=3`, `NOTE_LIKES_PER_DAY=100`(`_IP` 300), `NOTE_REPORTS_PER_DAY=10`(`_IP` 30), `NOTE_ACTION_MIN_INTERVAL_MS=1000`, `NOTE_SWEEP_SECONDS=60`.
- **클라이언트:** `game/notes.ts`(모델·문구, DOM 없음), `game/notePixels.ts`(16x16 쪽지·12x12 도장·♥·숫자 도트, 코드로 그림), `scenes/notesLayer.ts`(Phaser 이미지), `ui/noteView.ts`(쓰기 창 `openComposer`·펼친 쪽지 `NoteCard`), 입장 버튼은 채팅줄 왼쪽 `#note-btn`.

## 측정 구조 (T87, ADR-172·173)

- 앱: `app/metrics.py`(전용 레지스트리) → 별도 포트 127.0.0.1:9108 `/metrics`. 계측은 `run_harness`(요청 수·전체 지연), `VllmProvider`(HTTP 지연·usage 토큰), `LimitedProvider`(세마포어 대기·처리 중·대기 중). 라벨은 outcome/reason/model/status 만.
- 수집·시각화: 모델 서버 PC의 systemd `weatherchat-prometheus`·`weatherchat-grafana`(ADR-195, 설정은 `infra/monitoring/`, 설치는 `infra/systemd/install-monitoring.sh`, Prometheus 15일 + Grafana, 127.0.0.1 전용). 수집 대상 = 앱 9108 + 워커 9109 + vLLM `/metrics`(주소는 `server/.env`에서 `gen-targets.sh`가 gitignore 파일로 생성). 자세한 운영 절차는 `docs/14-monitoring.md`.

## 제보 비동기 처리 (T88, ADR-174·175)

```
브라우저 ─POST /api/reports─▶ 웹(검사·쿨다운·마스킹) ─XADD─▶ Redis Stream wc:jobs:report ─XREADGROUP(동시 8)─▶ 워커(python -m app.worker)
   ▲ 202 {job_id, position}        │                                                                           │ 하네스(vLLM/Mock) → SQLite 저장 → 보상 → 집계
   │                              └◀──── Pub/Sub wc:events ◀──── 결과 발행 + wc:job:{id}(TTL 10분) ◀──────────┘ 그다음 XACK+XDEL
   └◀ WS report_result(제보자만) · report_added(지역 방들) / 놓치면 GET /api/reports/jobs/{id} 폴링
```

- **경로 선택(웹):** 워커 생존 키 `wc:worker:alive` 없음 또는 Redis 오류 → 기존 동기 경로(201, `inline_no_worker`) / 미처리(`XLEN`) 24건 이상 → 큐에 안 넣고 웹이 `BusyProvider`로 규칙 정리기(201, `inline_busy`, 기존 busy 의미) / 그 외 → 큐(202, `async`).
- **작업 내용:** 마스킹된 본문·위치, 표시용 닉네임, 장소, 수집첩 열쇠 **해시**·접속 **해시**(원문 아님), 접수 시점의 기상청 스냅샷(JSON), 접수 시각. 마스킹 전 원문은 Redis에 두지 않는다.
- **처리 본체:** `app/reportflow.py:process_report`(웹 동기 경로와 워커 공용). 하네스 → `insert_report(job_id)`(job_id 유일 → 재처리 때 같은 행) → 보상(`CollectionService.reward(key_hash, who, …)`, request 없이 호출) → Redis 집계. 단계마다 `wc:job:{id}`에 체크포인트(`saved`·`rewarded`·`done`)를 남겨 재처리 때 저장·보상을 반복하지 않는다. 방송은 웹이 한다(워커는 현황판·방이 없음).
- **워커(`app/worker.py`):** 소비자 그룹 `harness`, 동시 `VLLM_MAX_CONCURRENCY`(8). 시작 시·30초마다 `XAUTOCLAIM`(시작 10초·평소 60초 이상 확인 안 된 것)으로 회수. 작업당 최대 3회 시도(실패하면 1초 쉬고 재시도) 뒤 `failed` 처리(`report_result.error`). 생존 키는 5초마다 갱신(TTL 15초). SIGTERM: 생존 키를 지우고(웹이 직접 처리하게) 진행 중 작업을 마친 뒤 종료(launchd `ExitTimeOut`·systemd `TimeoutStopSec` 30초).
- **웹 구독:** lifespan 에서 `wc:events` 구독(`reportjobs.run_event_listener`, 끊기면 1→10초 백오프 재연결, 같은 job_id 이벤트는 한 번만 처리). `RoomHub.send_to_session`으로 제보자에게 `report_result`, `announce_report`로 지역 방들에 `report_added`(현황판은 웹이 계산).
- **SQLite 공유:** 웹과 워커가 같은 파일에 쓰므로 `journal_mode=WAL`·연결 timeout 15초. `reports.job_id`(유일 부분 인덱스) 추가.
- **지표(ADR-173 확장):** `wc_report_queue_depth`(Gauge)·`wc_report_queue_wait_seconds`·`wc_report_e2e_seconds`(Histogram, 워커 포트 9109)·`wc_report_path_total{path=async|inline_busy|inline_no_worker}`(웹). 하네스 지표(`wc_harness_*`·`wc_vllm_*`)는 이제 워커 프로세스에서 쌓이므로 Prometheus 가 웹 9108 + 워커 9109 를 모두 긁는다(대시보드는 합계).
- **클라이언트:** `net/reportJob.ts`(WS 결과 + 1.5초 폴링 대기, 202보다 먼저 온 결과는 보관), `ui/reportPendingModel.ts`(문구·창 상태 결정), `reportModal.ts`(접수 창 '접수 완료 · 정리 중' 도트 + 대기 순번 → 같은 창에서 결과 카드·선물 상자, 창을 닫았으면 토스트).

## CI (T92, ADR-180-1)

- GitHub Actions `.github/workflows/ci.yml`: main push·PR마다 server(`ruff check`·`pytest`, fakeredis라 Redis 서비스 불필요)와 client(`tsc --noEmit`·`vitest`)를 돌린다. 비밀값 없이 Mock 경로로만 실행. CD는 하지 않고 배포는 `infra/launchd/redeploy.sh` 수동(WSL 전환 뒤에는 `infra/systemd/redeploy.sh`, DB 백업 포함).

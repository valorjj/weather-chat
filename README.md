[![CI](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml/badge.svg)](https://github.com/valorjj/weather-chat/actions/workflows/ci.yml)

# weather-chat

체감날씨 제보를 정형화해 2D 도트 광장으로 보여 주는 웹 서비스 (서울 25개 구 + 경기 12개 시 + 지하철역, 장소마다 광장 하나).

소개 페이지: 서비스가 어떻게 만들어졌는지(구성도·요청 흐름·장애 대응·개인정보)는 `/about`에서 도트풍 아이소메트릭 도해로 볼 수 있다(광장 현황판 제목 옆 ⓘ 아이콘). 개발 중에는 `http://localhost:5173/about`.

## 서버 실행

요구: [uv](https://docs.astral.sh/uv/), Python 3.12

```bash
cd server
cp .env.example .env   # 필요 시 수정 (기본: mock LLM)
uv sync
uv run uvicorn app.main:app --port 8080
```

- 상태 확인: `curl localhost:8080/api/health`
- 테스트: `uv run pytest` / 린트: `uv run ruff check .`
- Redis 없이 개발하려면 `WC_USE_FAKE_REDIS=true`. 실제 Redis는 `redis-server infra/redis.conf` (Homebrew).

## 클라이언트 실행

```bash
cd client
npm install
npm run dev   # http://localhost:5173 (서버 8080으로 /api·/ws 프록시)
```

테스트: `npm test`, 타입 검사: `npm run typecheck`, 빌드: `npm run build`.

## 공개 실행 (단일 출처)

FastAPI(8080) 하나가 빌드된 클라이언트(`client/dist`)와 `/api`, `/ws`를 함께 서빙한다. Cloudflare Tunnel(`weather.markflowing.com`)은 `http://127.0.0.1:8080`을 가리킨다.

```bash
cd client && npm run build
```

```bash
redis-server infra/redis.conf
```

```bash
cd server && uv run uvicorn app.main:app --host 127.0.0.1 --port 8080
```

- 반드시 `127.0.0.1`로 바인딩한다(ADR-024: 터널 Service도 `127.0.0.1:8080`). `0.0.0.0`으로 열지 않는다.
- `client/dist`가 없으면 서버는 경고만 남기고 뜨며 `/`는 안내 404를 돌려준다. 경로는 `WC_CLIENT_DIST_PATH`로 바꾼다.
- 개발 중에는 기존처럼 `npm run dev`(5173, `/api`·`/ws` 프록시)를 쓴다.
- **주의(ADR-065):** 상시 실행 중인 운영 앱은 `client/dist`를 직접 서빙하므로, 이 저장소에서 `npm run build`를 돌리면 곧바로 운영 화면에 반영된다. 8080은 운영 서버다.

### 상시 실행 (Mac, ADR-028)

sudo 없이 사용자 LaunchAgent(`com.weatherchat.redis`, `com.weatherchat.app`)로 등록한다. 로그인·재부팅 시 자동 기동, 비정상 종료 시 재시작(`KeepAlive`, 10초 간격).

```bash
infra/launchd/install.sh      # 클라이언트 빌드 → plist 렌더링 → 등록 → 상태 확인 (수동 실행 중인 redis·uvicorn 은 먼저 종료)
infra/launchd/redeploy.sh     # 배포 갱신: git pull 후 실행. 클라이언트 재빌드 + 앱 재시작
infra/launchd/uninstall.sh    # 해제 (로그는 유지)
```

- 로그: `~/Library/Logs/weather-chat/{redis,app}.{out,err}.log`
- 상태: `launchctl print gui/$(id -u)/com.weatherchat.app`
- 앱이 Redis보다 먼저 떠도 서버는 기동하고(현황판 기준값 저장만 로그 후 건너뜀) Redis 연결이 되면 이어서 동작한다. 앱이 죽으면 launchd가 재시작한다.
- 제보는 `WC_REPORT_RETENTION_DAYS`(기본 7일)가 지나면 자동 삭제된다(ADR-026).
- **주의:** LaunchAgent는 사용자가 로그인해 있어야 동작한다. 전원 복구 후에도 올라오게 하려면 시스템 설정 → 사용자 및 그룹 → 자동 로그인을 직접 설정해야 한다(FileVault가 켜져 있으면 불가).

## 로컬 Redis (ADR-011)

```bash
brew install redis            # 최초 1회
redis-server infra/redis.conf # 개발할 때만 실행 (127.0.0.1, 64MB, 스냅샷 없음)
redis-cli shutdown nosave     # 종료
```

Redis 없이 실행하려면 `WC_USE_FAKE_REDIS=true`를 설정한다.

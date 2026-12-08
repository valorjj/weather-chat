# weather-chat

체감날씨 제보를 정형화해 2D 도트 광장으로 보여 주는 웹 서비스 (MVP: 서울 강남구 단일 방).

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

## 로컬 Redis (ADR-011)

```bash
brew install redis            # 최초 1회
redis-server infra/redis.conf # 개발할 때만 실행 (127.0.0.1, 64MB, 스냅샷 없음)
redis-cli shutdown nosave     # 종료
```

Redis 없이 실행하려면 `WC_USE_FAKE_REDIS=true`를 설정한다.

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

(T6에서 추가)

## 로컬 Redis (ADR-011)

```bash
brew install redis            # 최초 1회
redis-server infra/redis.conf # 개발할 때만 실행 (127.0.0.1, 64MB, 스냅샷 없음)
redis-cli shutdown nosave     # 종료
```

Redis 없이 실행하려면 `WC_USE_FAKE_REDIS=true`를 설정한다.

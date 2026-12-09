"""Redis 실시간 상태: 쿨다운, 소품 고유 제보자, 키워드·무드 이벤트 (ADR-009/010/019)."""

from typing import Protocol

from app.config import Settings

PREFIX = "wc:"
KW_KEY = PREFIX + "kw:events"
MOOD_KEY = PREFIX + "mood:events"
_EXPIRE_MARGIN = 300


class RealtimeStore(Protocol):
    async def try_acquire_cooldown(self, session_id: str) -> tuple[bool, int]: ...
    async def record_props(self, session_id: str, props: list[str], now: int) -> None: ...
    async def record_keywords(self, report_id: int, keywords: list[str], now: int) -> None: ...
    async def record_mood(self, report_id: int, mood: str, now: int) -> None: ...
    async def prop_reporter_counts(self, now: int) -> dict[str, int]: ...
    async def keyword_events(self, now: int) -> list[tuple[int, str, int]]: ...
    async def mood_events(self, now: int) -> list[tuple[int, str, int]]: ...
    async def cache_set(self, key: str, value: str, ttl: int) -> None: ...
    async def cache_get(self, key: str) -> str | None: ...
    async def aclose(self) -> None: ...


class RedisRealtimeStore:
    # 집계 대상 소품 목록(06-assets-2d.md §2 순서). NONE 제외.
    PROPS = ("UMBRELLA", "MUFFLER", "GLOVES", "LIGHT_JACKET", "HEAVY_COAT", "MASK_OR_TISSUE")

    def __init__(self, redis, settings: Settings):
        self._r = redis
        self._cooldown = settings.REPORT_COOLDOWN_SECONDS
        self._window = settings.PROP_WINDOW_MINUTES * 60
        self._ttl = self._window + _EXPIRE_MARGIN

    async def try_acquire_cooldown(self, session_id: str) -> tuple[bool, int]:
        key = f"{PREFIX}cooldown:{session_id}"
        if await self._r.set(key, "1", nx=True, ex=self._cooldown):
            return True, 0
        ttl = await self._r.ttl(key)
        return False, max(int(ttl), 1)

    async def record_props(self, session_id: str, props: list[str], now: int) -> None:
        for prop in dict.fromkeys(props):
            if prop == "NONE":
                continue
            key = f"{PREFIX}prop:{prop}"
            await self._r.zadd(key, {session_id: now})
            await self._r.expire(key, self._ttl)

    async def _record_events(self, key: str, members: list[str], now: int) -> None:
        if not members:
            return
        await self._r.zadd(key, {m: now for m in members})
        await self._r.expire(key, self._ttl)

    async def record_keywords(self, report_id: int, keywords: list[str], now: int) -> None:
        members = [f"{report_id}:{k}" for k in dict.fromkeys(keywords)]
        await self._record_events(KW_KEY, members, now)

    async def record_mood(self, report_id: int, mood: str, now: int) -> None:
        await self._record_events(MOOD_KEY, [f"{report_id}:{mood}"], now)

    async def prop_reporter_counts(self, now: int) -> dict[str, int]:
        counts: dict[str, int] = {}
        for prop in self.PROPS:
            key = f"{PREFIX}prop:{prop}"
            await self._r.zremrangebyscore(key, "-inf", now - self._window)
            n = await self._r.zcard(key)
            if n:
                counts[prop] = int(n)
        return counts

    async def _events(self, key: str, now: int) -> list[tuple[int, str, int]]:
        await self._r.zremrangebyscore(key, "-inf", now - self._window)
        out = []
        for member, score in await self._r.zrange(key, 0, -1, withscores=True):
            rid, value = member.split(":", 1)
            out.append((int(rid), value, int(score)))
        return out

    async def keyword_events(self, now: int) -> list[tuple[int, str, int]]:
        return await self._events(KW_KEY, now)

    async def mood_events(self, now: int) -> list[tuple[int, str, int]]:
        return await self._events(MOOD_KEY, now)

    async def cache_set(self, key: str, value: str, ttl: int) -> None:
        await self._r.set(PREFIX + key, value, ex=ttl)

    async def cache_get(self, key: str) -> str | None:
        return await self._r.get(PREFIX + key)

    async def aclose(self) -> None:
        await self._r.aclose()


def build_realtime_store(settings: Settings) -> RedisRealtimeStore:
    if settings.USE_FAKE_REDIS:
        from fakeredis import aioredis as fake_aioredis  # dev 의존성: 이 분기에서만 import

        redis = fake_aioredis.FakeRedis(decode_responses=True)
    else:
        import redis.asyncio as aioredis

        redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return RedisRealtimeStore(redis, settings)

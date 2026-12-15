"""Redis 실시간 상태: 쿨다운, 소품 고유 제보자, 키워드·무드 이벤트 (ADR-009/010/019)."""

from typing import Protocol

from app.config import Settings

PREFIX = "wc:"
DEFAULT_REGION = "SEOUL_GANGNAM"  # 지역을 안 주면 강남 (구버전 호환, ADR-080)
_EXPIRE_MARGIN = 300


def region_key(region: str, suffix: str) -> str:
    """지역별 Redis 키 `wc:r:{region}:{suffix}` (docs/10-regions.md §2.1)."""
    return f"{PREFIX}r:{region}:{suffix}"


class RealtimeStore(Protocol):
    async def try_acquire_cooldown(self, session_id: str) -> tuple[bool, int]: ...
    async def record_props(
        self, session_id: str, props: list[str], now: int, region: str = DEFAULT_REGION
    ) -> None: ...
    async def record_keywords(
        self, report_id: int, keywords: list[str], now: int, region: str = DEFAULT_REGION
    ) -> None: ...
    async def record_mood(
        self, report_id: int, mood: str, now: int, region: str = DEFAULT_REGION
    ) -> None: ...
    async def record_gap(
        self, report_id: int, gap: str, now: int, region: str = DEFAULT_REGION
    ) -> None: ...
    async def prop_reporter_counts(
        self, now: int, region: str = DEFAULT_REGION
    ) -> dict[str, int]: ...
    async def gap_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]: ...
    async def keyword_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]: ...
    async def mood_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]: ...
    async def migrate_legacy_keys(self) -> int: ...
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

    @property
    def redis(self):
        """제보 큐·Pub/Sub(ADR-175)이 같은 연결을 쓴다."""
        return self._r

    async def try_acquire_cooldown(self, session_id: str) -> tuple[bool, int]:
        key = f"{PREFIX}cooldown:{session_id}"
        if await self._r.set(key, "1", nx=True, ex=self._cooldown):
            return True, 0
        ttl = await self._r.ttl(key)
        return False, max(int(ttl), 1)

    async def record_props(
        self, session_id: str, props: list[str], now: int, region: str = DEFAULT_REGION
    ) -> None:
        for prop in dict.fromkeys(props):
            if prop == "NONE":
                continue
            key = region_key(region, f"prop:{prop}")
            await self._r.zadd(key, {session_id: now})
            await self._r.expire(key, self._ttl)

    async def _record_events(self, key: str, members: list[str], now: int) -> None:
        if not members:
            return
        await self._r.zadd(key, {m: now for m in members})
        await self._r.expire(key, self._ttl)

    async def record_keywords(
        self, report_id: int, keywords: list[str], now: int, region: str = DEFAULT_REGION
    ) -> None:
        members = [f"{report_id}:{k}" for k in dict.fromkeys(keywords)]
        await self._record_events(region_key(region, "kw:events"), members, now)

    async def record_mood(
        self, report_id: int, mood: str, now: int, region: str = DEFAULT_REGION
    ) -> None:
        await self._record_events(region_key(region, "mood:events"), [f"{report_id}:{mood}"], now)

    async def record_gap(
        self, report_id: int, gap: str, now: int, region: str = DEFAULT_REGION
    ) -> None:
        await self._record_events(region_key(region, "gap:events"), [f"{report_id}:{gap}"], now)

    async def gap_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]:
        return await self._events(region_key(region, "gap:events"), now)

    async def prop_reporter_counts(self, now: int, region: str = DEFAULT_REGION) -> dict[str, int]:
        counts: dict[str, int] = {}
        for prop in self.PROPS:
            key = region_key(region, f"prop:{prop}")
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

    async def keyword_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]:
        return await self._events(region_key(region, "kw:events"), now)

    async def mood_events(
        self, now: int, region: str = DEFAULT_REGION
    ) -> list[tuple[int, str, int]]:
        return await self._events(region_key(region, "mood:events"), now)

    async def migrate_legacy_keys(self) -> int:
        """지역화 이전 키(`wc:kw:events` 등)를 강남 키로 옮긴다(기동 시 1회, 멱등).

        새 키가 이미 있으면 건너뛴다(덮어쓰지 않음). 옮긴 키 수를 돌려준다.
        """
        pairs = [(PREFIX + "kw:events", region_key(DEFAULT_REGION, "kw:events"))]
        pairs.append((PREFIX + "mood:events", region_key(DEFAULT_REGION, "mood:events")))
        pairs += [
            (f"{PREFIX}prop:{p}", region_key(DEFAULT_REGION, f"prop:{p}")) for p in self.PROPS
        ]
        moved = 0
        for old, new in pairs:
            if await self._r.exists(old) and not await self._r.exists(new):
                await self._r.rename(old, new)
                moved += 1
        return moved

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

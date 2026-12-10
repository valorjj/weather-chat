import asyncio

import pytest

from app.config import Settings
from app.harness.pipeline import run_harness
from app.harness.providers import LimitedProvider, ProviderBusy, build_provider


class Slow:
    def __init__(self, delay=0.05, fail=False):
        self.delay, self.fail = delay, fail
        self.active = self.peak = self.calls = 0

    async def generate(self, text, location_hint):
        self.calls += 1
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await asyncio.sleep(self.delay)
            if self.fail:
                raise RuntimeError("boom")
            return {"ok": True}
        finally:
            self.active -= 1


async def test_concurrency_never_exceeds_limit():
    inner = Slow()
    p = LimitedProvider(inner, max_concurrency=3, max_queue=20)
    res = await asyncio.gather(*(p.generate("a", "") for _ in range(10)))
    assert len(res) == 10 and inner.peak == 3 and p.waiting == 0


async def test_queue_overflow_raises_busy_immediately():
    inner = Slow(delay=0.1)
    p = LimitedProvider(inner, max_concurrency=2, max_queue=3)
    results = await asyncio.gather(*(p.generate("a", "") for _ in range(8)), return_exceptions=True)
    busy = [r for r in results if isinstance(r, ProviderBusy)]
    ok = [r for r in results if isinstance(r, dict)]
    assert len(ok) == 5 and len(busy) == 3  # 2 처리 + 3 대기, 나머지 3 거절
    assert inner.calls == 5 and p.waiting == 0


async def test_slot_released_on_error():
    inner = Slow(fail=True)
    p = LimitedProvider(inner, max_concurrency=1, max_queue=5)
    for _ in range(3):
        with pytest.raises(RuntimeError):
            await p.generate("a", "")
    inner.fail = False
    assert await p.generate("a", "") == {"ok": True}


async def test_busy_becomes_fallback_in_pipeline():
    inner = Slow(delay=0.1)
    p = LimitedProvider(inner, max_concurrency=1, max_queue=0)
    first = asyncio.create_task(run_harness("춥네요", "", p))
    await asyncio.sleep(0.01)
    second = await run_harness("춥네요", "", p)
    assert (
        second.is_fallback is False and second.source == "rules"
    )  # 대기열 0 → 규칙 정리기(ADR-096)
    third = await run_harness("점심 뭐 먹지", "", p)
    assert third.is_fallback is True  # 규칙도 못 잡으면 폴백
    await first


async def test_invalid_args():
    with pytest.raises(ValueError):
        LimitedProvider(Slow(), max_concurrency=0, max_queue=1)


def test_build_provider_wraps_vllm_only():
    s = Settings(_env_file=None, LLM_PROVIDER="vllm", VLLM_MODEL="m")
    assert isinstance(build_provider(s), LimitedProvider)
    assert not isinstance(build_provider(Settings(_env_file=None)), LimitedProvider)

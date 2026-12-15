"""제공자 동시 호출 상한 (ADR-036).

vLLM `--max-num-seqs`(8)만큼만 동시에 보내고 나머지는 대기시킨다. 대기 인원이 `max_queue`를
넘으면 기다리지 않고 `ProviderBusy`를 던져 파이프라인이 즉시 폴백하게 한다.
세마포어 대기 시간은 제공자 HTTP 타임아웃(8초)에 포함되지 않으므로, 대기열 상한이 곧
최악 지연 상한이다(대기 16건 ≈ 2파도 × 2.5초 + 처리 2.5초 ≈ 7.5초).
"""

import asyncio
import time

from app import metrics
from app.harness.providers.base import LLMHarnessProvider


class ProviderBusy(Exception):
    """동시 처리·대기열이 가득 차 제보를 받을 수 없음."""


class LimitedProvider:
    def __init__(self, inner: LLMHarnessProvider, max_concurrency: int, max_queue: int) -> None:
        if max_concurrency < 1 or max_queue < 0:
            raise ValueError("max_concurrency>=1, max_queue>=0 이어야 합니다")
        self._inner = inner
        self._sem = asyncio.Semaphore(max_concurrency)
        self._max_queue = max_queue
        self._waiting = 0

    @property
    def waiting(self) -> int:
        return self._waiting

    async def generate(self, text: str, location_hint: str, **kwargs) -> dict:
        waited_from = time.perf_counter()
        if self._sem.locked():  # 빈 슬롯이 없으면 대기열로
            if self._waiting >= self._max_queue:
                raise ProviderBusy("vLLM 대기열이 가득 찼습니다")
            self._waiting += 1
            metrics.WAITING.inc()
            try:
                await self._sem.acquire()
            finally:
                self._waiting -= 1
                metrics.WAITING.dec()
        else:
            await self._sem.acquire()
        metrics.SEM_WAIT_SECONDS.observe(time.perf_counter() - waited_from)
        metrics.INFLIGHT.inc()
        try:
            return await self._inner.generate(text, location_hint, **kwargs)
        finally:
            metrics.INFLIGHT.dec()
            self._sem.release()

    def __getattr__(self, name: str):  # aclose 등은 안쪽 제공자로 전달
        return getattr(self._inner, name)


class BusyProvider:
    """항상 busy. 역압으로 큐에 못 넣는 제보를 규칙 정리기 경로로 보낼 때 쓴다(ADR-175)."""

    async def generate(self, text: str, location_hint: str, **kwargs) -> dict:
        raise ProviderBusy("제보 큐가 가득 찼습니다")

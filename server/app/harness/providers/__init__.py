from app.config import Settings
from app.harness.providers.base import LLMHarnessProvider
from app.harness.providers.limited import LimitedProvider, ProviderBusy
from app.harness.providers.mock import MockLLMProvider
from app.harness.providers.vllm import VllmProvider

__all__ = [
    "LLMHarnessProvider",
    "LimitedProvider",
    "MockLLMProvider",
    "ProviderBusy",
    "VllmProvider",
    "build_provider",
]


def build_provider(settings: Settings) -> LLMHarnessProvider:
    if settings.LLM_PROVIDER == "vllm":
        return LimitedProvider(
            VllmProvider(
                base_url=settings.VLLM_BASE_URL,
                model=settings.VLLM_MODEL,
                timeout=settings.VLLM_TIMEOUT_SECONDS,
            ),
            max_concurrency=settings.VLLM_MAX_CONCURRENCY,
            max_queue=settings.VLLM_MAX_QUEUE,
        )
    return MockLLMProvider()

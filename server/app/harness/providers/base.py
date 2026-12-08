from typing import Protocol


class LLMHarnessProvider(Protocol):
    """정본 스키마 형태의 dict를 반환하는 제공자. 실패 시 예외를 던진다."""

    async def generate(self, text: str, location_hint: str) -> dict: ...

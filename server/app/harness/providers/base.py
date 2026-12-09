from typing import Protocol


class LLMHarnessProvider(Protocol):
    """정본 스키마 형태의 dict를 반환하는 제공자. 실패 시 예외를 던진다.

    weather_context(기상청 실황 요약)는 있을 때만 키워드 인자로 전달된다(없으면 아예 안 넘긴다).
    """

    async def generate(
        self, text: str, location_hint: str, *, weather_context: str | None = None
    ) -> dict: ...

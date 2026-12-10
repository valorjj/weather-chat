from typing import Protocol

from app.regions import Region


class LLMHarnessProvider(Protocol):
    """정본 스키마 형태의 dict를 반환하는 제공자. 실패 시 예외를 던진다.

    기상청 실황은 제공자에 넘기지 않는다(ADR-067): forecast_gap은 후처리가 서버에서 계산한다.
    """

    async def generate(
        self, text: str, location_hint: str, region: Region | None = None
    ) -> dict: ...

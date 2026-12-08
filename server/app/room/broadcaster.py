from typing import Protocol


class RoomBroadcaster(Protocol):
    async def broadcast(self, message: dict) -> None: ...


class NullBroadcaster:
    """아무것도 하지 않는 브로드캐스터 (T5가 실제 구현으로 교체)."""

    async def broadcast(self, message: dict) -> None:
        return None

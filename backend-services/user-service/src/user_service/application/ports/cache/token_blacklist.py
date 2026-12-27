from typing import Protocol


class TokenBlacklistRepository(Protocol):
    async def add(self, token: str, ttl_seconds: int) -> None: ...

    async def contains(self, token: str) -> bool: ...

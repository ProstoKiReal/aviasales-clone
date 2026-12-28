import hashlib

from redis.asyncio import Redis

from user_service.application.ports.cache import TokenBlacklistRepository


class RedisTokenBlacklistRepository(TokenBlacklistRepository):
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def add(self, token: str, ttl_seconds: int) -> None:
        if ttl_seconds <= 0:
            return
        await self._redis.set(self._key(token), "1", ex=ttl_seconds)

    async def contains(self, token: str) -> bool:
        return bool(await self._redis.exists(self._key(token)))

    @staticmethod
    def _key(token: str) -> str:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        return f"token_blacklist:{token_hash}"

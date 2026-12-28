import hashlib
from unittest.mock import AsyncMock

from user_service.infrastructure.cache.redis_token_blacklist import (
    RedisTokenBlacklistRepository,
)


async def test_redis_blacklist_stores_hashed_key_with_ttl():
    redis = AsyncMock()
    redis.exists.return_value = 0
    repository = RedisTokenBlacklistRepository(redis)
    token = "secret-token"
    expected_key = (
        "token_blacklist:"
        f"{hashlib.sha256(token.encode()).hexdigest()}"
    )

    await repository.add(token, ttl_seconds=60)

    redis.set.assert_awaited_once_with(expected_key, "1", ex=60)

    redis.exists.return_value = 1
    assert await repository.contains(token) is True
    redis.exists.assert_awaited_once_with(expected_key)


async def test_redis_blacklist_skips_non_positive_ttl():
    redis = AsyncMock()
    redis.exists.return_value = 0
    repository = RedisTokenBlacklistRepository(redis)

    await repository.add("token", ttl_seconds=0)

    redis.set.assert_not_awaited()
    assert await repository.contains("token") is False

import uuid

from user_service.infrastructure.cache.redis_token_blacklist import (
    RedisTokenBlacklistRepository,
)


async def test_redis_token_blacklist_add_and_contains(redis_client):
    repository = RedisTokenBlacklistRepository(redis_client)
    token = f"token-{uuid.uuid4()}"

    assert await repository.contains(token) is False

    await repository.add(token, ttl_seconds=60)

    assert await repository.contains(token) is True


async def test_redis_token_blacklist_ignores_non_positive_ttl(redis_client):
    repository = RedisTokenBlacklistRepository(redis_client)
    token = f"token-{uuid.uuid4()}"

    await repository.add(token, ttl_seconds=0)

    assert await repository.contains(token) is False

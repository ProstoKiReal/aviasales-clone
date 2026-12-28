from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.infrastructure.cache.redis_token_blacklist import (
    RedisTokenBlacklistRepository,
)
from user_service.setup.config import Config


class RedisProvider(Provider):
    scope = Scope.APP

    @provide
    def get_redis_client(self, config: Config) -> Redis:
        return Redis(
            host=config.redis.HOST,
            port=config.redis.PORT,
            db=config.redis.DB,
            password=config.redis.PASSWORD or None,
            decode_responses=True,
        )

    @provide
    def get_token_blacklist_repository(
        self,
        redis: Redis,
    ) -> TokenBlacklistRepository:
        return RedisTokenBlacklistRepository(redis)

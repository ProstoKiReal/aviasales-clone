from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from user_service.setup.di.providers.database import DatabaseProvider
from user_service.setup.di.providers.redis import RedisProvider


async def test_database_provider_creates_engine_and_session():
    config = SimpleNamespace(
        database=SimpleNamespace(
            URL="postgresql+asyncpg://user:password@localhost/db",
        ),
    )
    provider = DatabaseProvider()

    engine = provider.get_engine(config)
    session_factory = provider.get_session_factory(engine)

    assert engine.url.drivername == "postgresql+asyncpg"
    assert callable(session_factory)
    await engine.dispose()


async def test_database_provider_yields_session():
    session = MagicMock()
    session_context = MagicMock()
    session_context.__aenter__ = AsyncMock(return_value=session)
    session_context.__aexit__ = AsyncMock(return_value=None)
    session_factory = MagicMock(return_value=session_context)
    provider = DatabaseProvider()
    generator = provider.get_db_session(session_factory)
    assert await anext(generator) is session
    await generator.aclose()
    session_context.__aexit__.assert_awaited_once()


def test_redis_provider_creates_client_and_repository():
    config = SimpleNamespace(
        redis=SimpleNamespace(
            HOST="redis",
            PORT=6379,
            DB=0,
            PASSWORD="secret",
        ),
    )
    provider = RedisProvider()

    client = provider.get_redis_client(config)
    repository = provider.get_token_blacklist_repository(client)

    assert client.connection_pool.connection_kwargs["host"] == "redis"
    assert client.connection_pool.connection_kwargs["port"] == 6379
    assert repository is not None

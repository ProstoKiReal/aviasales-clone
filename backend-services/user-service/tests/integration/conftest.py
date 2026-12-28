from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from dishka import Provider
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .async_db_fixtures import (  # noqa: E402
    engine,
    postgres,
    run_migrations,
    session,
    session_factory,
    template_db_engine,
    test_postgres_url,
)
from .rabbitmq_fixtures import (  # noqa: E402
    rabbitmq_container,
    rabbitmq_url,
)
from .redis_fixtures import (  # noqa: E402
    redis_client,
    redis_container,
    redis_url,
)
from .providers import (  # noqa: E402
    InMemoryTokenBlacklistRepository,
    RecordingEventPublisher,
    DatabaseTestProvider,
    EventPublisherTestProvider,
    TokenBlacklistTestProvider,
)
from user_service.run import make_app  # noqa: E402

__all__ = [
    "engine",
    "postgres",
    "rabbitmq_container",
    "rabbitmq_url",
    "redis_client",
    "redis_container",
    "redis_url",
    "run_migrations",
    "session",
    "session_factory",
    "template_db_engine",
    "test_postgres_url",
]


@pytest.fixture
def event_publisher() -> RecordingEventPublisher:
    return RecordingEventPublisher()


@pytest.fixture
def token_blacklist() -> InMemoryTokenBlacklistRepository:
    return InMemoryTokenBlacklistRepository()


@pytest.fixture
def blacklist_token(token_blacklist: InMemoryTokenBlacklistRepository):
    async def _blacklist_token(token: str) -> None:
        await token_blacklist.add(token, 60)

    return _blacklist_token


@pytest_asyncio.fixture
async def test_providers(
    session_factory: async_sessionmaker[AsyncSession],
    event_publisher: RecordingEventPublisher,
    token_blacklist: InMemoryTokenBlacklistRepository,
) -> list[Provider]:
    return [
        DatabaseTestProvider(session_factory),
        EventPublisherTestProvider(event_publisher),
        TokenBlacklistTestProvider(token_blacklist),
    ]


@pytest_asyncio.fixture
async def app(test_providers: list[Provider]) -> FastAPI:
    return make_app(*test_providers)


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as http_client:
        yield http_client

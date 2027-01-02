from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from dishka import Provider
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from user_service.application.ports.geocoding import Geocoder
from user_service.run import make_app

from .async_db_fixtures import (
    engine,
    postgres,
    run_migrations,
    session,
    session_factory,
    template_db_engine,
    test_postgres_url,
)
from .providers import (
    DatabaseTestProvider,
    EventPublisherTestProvider,
    GeocoderTestProvider,
    InMemoryTokenBlacklistRepository,
    RecordingEventPublisher,
    StorageTestProvider,
    TokenBlacklistTestProvider,
)
from .rabbitmq_fixtures import (
    rabbitmq_container,
    rabbitmq_url,
)
from .redis_fixtures import (
    redis_client,
    redis_container,
    redis_url,
)
from .s3_fixtures import (
    object_storage,
    s3_buckets,
    s3_config,
    s3_container,
    s3_endpoint,
)

__all__ = [
    "engine",
    "object_storage",
    "postgres",
    "rabbitmq_container",
    "rabbitmq_url",
    "redis_client",
    "redis_container",
    "redis_url",
    "run_migrations",
    "s3_buckets",
    "s3_config",
    "s3_container",
    "s3_endpoint",
    "session",
    "session_factory",
    "template_db_engine",
    "test_postgres_url",
]


@pytest.fixture
def event_publisher() -> RecordingEventPublisher:
    return RecordingEventPublisher()


@pytest.fixture
def geocoder() -> AsyncMock:
    mock = AsyncMock(spec=Geocoder)
    mock.search.return_value = []
    return mock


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
    object_storage,
    geocoder: AsyncMock,
) -> list[Provider]:
    return [
        DatabaseTestProvider(session_factory),
        EventPublisherTestProvider(event_publisher),
        TokenBlacklistTestProvider(token_blacklist),
        StorageTestProvider(object_storage),
        GeocoderTestProvider(geocoder),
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

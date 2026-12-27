from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

SERVICE_ROOT = Path(__file__).resolve().parents[2]

_env_file = SERVICE_ROOT / ".env"
if not _env_file.exists():
    _env_file = SERVICE_ROOT / ".env.example"
load_dotenv(_env_file)

from .async_db_fixtures import (  # noqa: E402
    engine,
    postgres,
    run_migrations,
    session,
    session_factory,
    template_db_engine,
    test_postgres_url,
)
from .providers import (  # noqa: E402
    RecordingEventPublisher,
    TestDatabaseProvider,
    TestEventPublisherProvider,
)
from user_service.run import make_app  # noqa: E402

__all__ = [
    "engine",
    "postgres",
    "run_migrations",
    "session",
    "session_factory",
    "template_db_engine",
    "test_postgres_url",
]


@pytest.fixture
def event_publisher() -> RecordingEventPublisher:
    return RecordingEventPublisher()


@pytest_asyncio.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession],
    event_publisher: RecordingEventPublisher,
) -> AsyncIterator[AsyncClient]:
    app = make_app(
        TestDatabaseProvider(session_factory),
        TestEventPublisherProvider(event_publisher),
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as http_client:
        yield http_client

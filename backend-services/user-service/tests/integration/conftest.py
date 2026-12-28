from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from dishka import Provider
from dotenv import load_dotenv
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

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
from user_service.application.utils.jwt_utils import JWTUtils  # noqa: E402
from user_service.run import make_app  # noqa: E402
from user_service.setup.config import config  # noqa: E402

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


@pytest.fixture(scope="session", autouse=True)
def jwt_keys(tmp_path_factory: pytest.TempPathFactory) -> None:
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()

    keys_dir = tmp_path_factory.mktemp("jwt")
    private_key_path = keys_dir / "jwt-private.pem"
    public_key_path = keys_dir / "jwt-public.pem"

    private_key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ),
    )
    public_key_path.write_bytes(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
    )

    config.auth_jwt.PRIVATE_KEY = private_key_path
    config.auth_jwt.PUBLIC_KEY = public_key_path


@pytest.fixture
def jwt_utils():
    return JWTUtils(config)

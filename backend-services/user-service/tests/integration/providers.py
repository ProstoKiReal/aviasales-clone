from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from user_service.application.events import EventType
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.ports.geocoding import Geocoder
from user_service.application.ports.storage import ObjectStorage


class RecordingEventPublisher(EventPublisher):
    def __init__(self) -> None:
        self.events: list[tuple[EventType, dict[str, str]]] = []

    async def publish(
        self,
        event: EventType,
        payload: dict[str, str],
    ) -> None:
        self.events.append((event, payload))


class DatabaseTestProvider(Provider):
    scope = Scope.REQUEST

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        super().__init__()
        self._session_factory = session_factory

    @provide
    async def get_db_session(self) -> AsyncGenerator[AsyncSession]:
        async with self._session_factory() as session:
            yield session


class EventPublisherTestProvider(Provider):
    scope = Scope.APP

    def __init__(self, publisher: EventPublisher) -> None:
        super().__init__()
        self._publisher = publisher

    @provide
    def get_event_publisher(self) -> EventPublisher:
        return self._publisher


class InMemoryTokenBlacklistRepository(TokenBlacklistRepository):
    def __init__(self) -> None:
        self.tokens: dict[str, int] = {}

    async def add(self, token: str, ttl_seconds: int) -> None:
        self.tokens[token] = ttl_seconds

    async def contains(self, token: str) -> bool:
        return token in self.tokens


class TokenBlacklistTestProvider(Provider):
    scope = Scope.APP

    def __init__(self, repository: TokenBlacklistRepository) -> None:
        super().__init__()
        self._repository = repository

    @provide
    def get_token_blacklist_repository(self) -> TokenBlacklistRepository:
        return self._repository


class StorageTestProvider(Provider):
    scope = Scope.APP

    def __init__(self, storage: ObjectStorage) -> None:
        super().__init__()
        self._storage = storage

    @provide
    def get_object_storage(self) -> ObjectStorage:
        return self._storage


class GeocoderTestProvider(Provider):
    scope = Scope.APP

    def __init__(self, geocoder: Geocoder) -> None:
        super().__init__()
        self._geocoder = geocoder

    @provide
    def get_geocoder(self) -> Geocoder:
        return self._geocoder

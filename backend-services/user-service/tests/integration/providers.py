from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher


class RecordingEventPublisher(EventPublisher):
    def __init__(self) -> None:
        self.events: list[tuple[EventType, dict[str, str]]] = []

    async def publish(
        self,
        event: EventType,
        payload: dict[str, str],
    ) -> None:
        self.events.append((event, payload))


class TestDatabaseProvider(Provider):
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


class TestEventPublisherProvider(Provider):
    scope = Scope.APP

    def __init__(self, publisher: EventPublisher) -> None:
        super().__init__()
        self._publisher = publisher

    @provide
    def get_event_publisher(self) -> EventPublisher:
        return self._publisher

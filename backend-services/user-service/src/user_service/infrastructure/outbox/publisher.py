from faststream_outbox import OutboxBroker
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher


class OutboxEventPublisher(EventPublisher):
    def __init__(
        self,
        outbox_broker: OutboxBroker,
        session: AsyncSession,
    ) -> None:
        self._outbox_broker = outbox_broker
        self._session = session

    async def publish(
        self,
        event: EventType,
        payload: dict[str, str],
    ) -> None:
        await self._outbox_broker.publish(
            payload,
            queue=event.value,
            session=self._session,
        )

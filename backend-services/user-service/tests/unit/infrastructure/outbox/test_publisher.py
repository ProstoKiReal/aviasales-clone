from unittest.mock import AsyncMock, MagicMock

from user_service.application.events import EventType
from user_service.infrastructure.outbox import OutboxEventPublisher


async def test_outbox_event_publisher_publishes_to_event_queue():
    broker = AsyncMock()
    session = MagicMock()
    publisher = OutboxEventPublisher(broker, session)
    payload = {"email": "test@example.com"}

    await publisher.publish(EventType.USER_REGISTERED, payload)

    broker.publish.assert_awaited_once_with(
        payload,
        queue=EventType.USER_REGISTERED.value,
        session=session,
    )

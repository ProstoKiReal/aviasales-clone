import asyncio
import uuid

from faststream.rabbit import RabbitBroker, RabbitRouter
from faststream_outbox import OutboxBroker, OutboxRouter

from user_service.application.events import EventType
from user_service.infrastructure.database.models.outbox import outbox_table
from user_service.infrastructure.outbox import (
    OutboxEventPublisher,
    register_event_relays,
)


async def test_outbox_relay_publishes_event_to_rabbitmq(
    engine,
    session,
    rabbitmq_url,
):
    outbox_broker = OutboxBroker(engine, outbox_table=outbox_table)
    rabbit_broker = RabbitBroker(rabbitmq_url)
    outbox_router = OutboxRouter()
    rabbit_router = RabbitRouter()
    register_event_relays(
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )
    outbox_broker.include_router(outbox_router)
    rabbit_broker.include_router(rabbit_router)

    received_event = asyncio.Event()
    received_messages: list[dict] = []

    @rabbit_broker.subscriber(EventType.USER_REGISTERED.value)
    async def handle_user_registered(body: dict) -> None:
        received_messages.append(body)
        received_event.set()

    payload = {
        "user_id": str(uuid.uuid4()),
        "email": "test@example.com",
        "username": "testuser",
        "verification_token": str(uuid.uuid4()),
    }

    await rabbit_broker.start()
    await outbox_broker.start()
    try:
        publisher = OutboxEventPublisher(outbox_broker, session)

        await publisher.publish(EventType.USER_REGISTERED, payload)
        await session.commit()

        await asyncio.wait_for(received_event.wait(), timeout=10)

        assert received_messages == [payload]
    finally:
        await outbox_broker.stop()
        await rabbit_broker.stop()

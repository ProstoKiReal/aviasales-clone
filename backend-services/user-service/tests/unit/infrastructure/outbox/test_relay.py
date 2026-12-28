from unittest.mock import MagicMock

from user_service.application.events import EventType
from user_service.infrastructure.outbox.relay import register_event_relays


async def test_register_event_relays_registers_both_handlers():
    handlers = {}

    def subscribe(queue):
        def decorator(handler):
            handlers[queue] = handler
            return handler

        return decorator

    outbox_router = MagicMock()
    outbox_router.subscriber.side_effect = subscribe
    rabbit_router = MagicMock()
    rabbit_router.publisher.return_value = MagicMock(
        side_effect=lambda handler: handler,
    )

    register_event_relays(
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )

    assert outbox_router.subscriber.call_count == 2
    assert rabbit_router.publisher.call_count == 2
    assert set(handlers) == {
        EventType.USER_REGISTERED.value,
        EventType.OTP_REQUESTED.value,
    }
    for event in EventType:
        body = {"event": event.value}
        assert await handlers[event.value](body) == body

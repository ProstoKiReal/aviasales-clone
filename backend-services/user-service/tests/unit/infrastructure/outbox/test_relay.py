from unittest.mock import MagicMock

from faststream.response import Response
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from user_service.application.events import EventType
from user_service.infrastructure.outbox.relay import register_event_relays

trace.set_tracer_provider(TracerProvider())


def _register_handlers():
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
    return handlers, outbox_router, rabbit_router


async def test_register_event_relays_registers_both_handlers():
    handlers, outbox_router, rabbit_router = _register_handlers()

    assert outbox_router.subscriber.call_count == 2
    assert rabbit_router.publisher.call_count == 2
    assert set(handlers) == {
        EventType.USER_REGISTERED.value,
        EventType.OTP_REQUESTED.value,
    }
    for event in EventType:
        body = {"event": event.value}
        response = await handlers[event.value](body, traceparent="", tracestate="")
        assert isinstance(response, Response)
        assert response.body == body


async def test_register_event_relays_propagates_trace_context():
    handlers, _, _ = _register_handlers()
    trace_id = "1" * 32
    parent_span_id = "2" * 16
    traceparent = f"00-{trace_id}-{parent_span_id}-01"

    response = await handlers[EventType.USER_REGISTERED.value](
        {"event": "user.registered"},
        traceparent=traceparent,
        tracestate="",
    )

    assert response.headers["traceparent"].startswith(f"00-{trace_id}-")
    assert response.headers["traceparent"].split("-")[2] != parent_span_id

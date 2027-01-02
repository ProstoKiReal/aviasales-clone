from unittest.mock import AsyncMock, MagicMock

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from user_service.application.events import EventType
from user_service.infrastructure.outbox import OutboxEventPublisher


async def test_outbox_event_publisher_publishes_to_event_queue():
    broker = AsyncMock()
    session = MagicMock()
    publisher = OutboxEventPublisher(broker, session)
    payload = {"email": "test@example.com"}

    await publisher.publish(EventType.USER_REGISTERED, payload)

    broker.publish.assert_awaited_once()
    args, kwargs = broker.publish.await_args
    assert args == (payload,)
    assert kwargs["queue"] == EventType.USER_REGISTERED.value
    assert kwargs["session"] is session


async def test_outbox_event_publisher_propagates_trace_context():
    broker = AsyncMock()
    session = MagicMock()
    publisher = OutboxEventPublisher(broker, session)
    payload = {"email": "test@example.com"}
    tracer = TracerProvider().get_tracer("test")
    parent = tracer.start_span("request")

    with trace.use_span(parent, end_on_exit=False):
        await publisher.publish(EventType.USER_REGISTERED, payload)

    kwargs = broker.publish.await_args.kwargs
    assert kwargs["queue"] == EventType.USER_REGISTERED.value
    traceparent = kwargs["headers"]["traceparent"]
    assert traceparent.startswith(f"00-{parent.get_span_context().trace_id:032x}-")

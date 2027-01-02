from faststream_outbox import OutboxBroker
from opentelemetry import propagate, trace
from opentelemetry.trace import SpanKind
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher

_tracer = trace.get_tracer(__name__)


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
        attributes = {
            "messaging.system": "rabbitmq",
            "messaging.destination.name": event.value,
            "messaging.operation": "publish",
        }
        with _tracer.start_as_current_span(
            f"publish {event.value}",
            kind=SpanKind.PRODUCER,
            attributes=attributes,
        ):
            headers: dict[str, str] = {}
            propagate.inject(headers)
            if headers:
                await self._outbox_broker.publish(
                    payload,
                    queue=event.value,
                    session=self._session,
                    headers=headers,
                )
            else:
                await self._outbox_broker.publish(
                    payload,
                    queue=event.value,
                    session=self._session,
                )

from faststream import Header
from faststream.rabbit import RabbitRouter
from faststream.response import Response
from faststream_outbox import OutboxRouter
from opentelemetry import propagate, trace
from opentelemetry.trace import SpanKind

from user_service.application.events import EventType

_tracer = trace.get_tracer(__name__)


def _relay(queue: str, body: dict, traceparent: str, tracestate: str) -> Response:
    carrier: dict[str, str] = {}
    if traceparent:
        carrier["traceparent"] = traceparent
    if tracestate:
        carrier["tracestate"] = tracestate

    parent_context = propagate.extract(carrier)
    attributes = {
        "messaging.system": "rabbitmq",
        "messaging.destination.name": queue,
        "messaging.operation": "publish",
    }
    with _tracer.start_as_current_span(
        f"relay {queue}",
        context=parent_context,
        kind=SpanKind.PRODUCER,
        attributes=attributes,
    ):
        headers: dict[str, str] = {}
        propagate.inject(headers)
        return Response(body, headers=headers)


def register_event_relays(
    outbox_router: OutboxRouter,
    rabbit_router: RabbitRouter,
) -> None:
    user_registered_publisher = rabbit_router.publisher(
        EventType.USER_REGISTERED.value,
        mandatory=False,
    )

    @user_registered_publisher
    @outbox_router.subscriber(EventType.USER_REGISTERED.value)
    async def relay_user_registered(
        body: dict,
        traceparent: str = Header("traceparent", default=""),
        tracestate: str = Header("tracestate", default=""),
    ) -> Response:
        return _relay(
            EventType.USER_REGISTERED.value,
            body,
            traceparent,
            tracestate,
        )

    otp_requested_publisher = rabbit_router.publisher(
        EventType.OTP_REQUESTED.value,
        mandatory=False,
    )

    @otp_requested_publisher
    @outbox_router.subscriber(EventType.OTP_REQUESTED.value)
    async def relay_otp_requested(
        body: dict,
        traceparent: str = Header("traceparent", default=""),
        tracestate: str = Header("tracestate", default=""),
    ) -> Response:
        return _relay(
            EventType.OTP_REQUESTED.value,
            body,
            traceparent,
            tracestate,
        )

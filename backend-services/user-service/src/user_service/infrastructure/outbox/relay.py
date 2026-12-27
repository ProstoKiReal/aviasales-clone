from faststream.rabbit.fastapi import RabbitRouter
from faststream_outbox.fastapi import OutboxRouter

from user_service.application.events import EventType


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
    async def relay_user_registered(body: dict) -> dict:
        return body

    otp_requested_publisher = rabbit_router.publisher(
        EventType.OTP_REQUESTED.value,
        mandatory=False,
    )

    @otp_requested_publisher
    @outbox_router.subscriber(EventType.OTP_REQUESTED.value)
    async def relay_otp_requested(body: dict) -> dict:
        return body

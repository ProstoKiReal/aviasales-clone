from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher
from user_service.domain.users.entities import User


async def _publish_otp_requested(
    event_publisher: EventPublisher,
    user: User,
    otp_code: str,
) -> None:
    await event_publisher.publish(
        EventType.OTP_REQUESTED,
        {
            "user_id": user.id,
            "email": user.email,
            "otp_code": otp_code,
        },
    )

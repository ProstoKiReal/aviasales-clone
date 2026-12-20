import re

from user_service.application.events import EventType
from user_service.application.ports.events import EventPublisher
from user_service.application.utils.jwt_utils import (
    create_access_token,
    create_refresh_token,
)
from user_service.domain.users.value_objects import UserRole
from user_service.presentation.http.v1.schemas.user import TokenPair, UserResponse


def _validate_password(password: str, role: UserRole) -> None:
    if role in [UserRole.ADMIN]:
        if len(password) < 12:
            raise ValueError(
                "Password must be at least 12 characters long ",
                "for admin/employee roles",
            )

        if not re.search(r"[A-Z]", password):
            raise ValueError(
                "Password must contain at least one uppercase letter",
            )

        if not re.search(r"[0-9]", password):
            raise ValueError("Password must contain at least one digit")

        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValueError(
                "Password must contain at least one special character",
            )

    else:
        if len(password) < 8:
            raise ValueError(
                "Password must be at least 8 characters long for user role"
            )

        if not re.search(r"[A-Z]", password):
            raise ValueError(
                "Password must contain at least one uppercase letter",
            )

        if not re.search(r"[0-9]", password):
            raise ValueError("Password must contain at least one digit")


def _to_user_response(user) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
    )


def _create_token_pair(user_id: int) -> TokenPair:
    return TokenPair(
        access_token=create_access_token({"sub": str(user_id)}),
        refresh_token=create_refresh_token({"sub": str(user_id)}),
    )


async def _publish_otp_requested(
    event_publisher: EventPublisher,
    user,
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

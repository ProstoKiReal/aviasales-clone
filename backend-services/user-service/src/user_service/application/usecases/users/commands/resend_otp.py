from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.common import _publish_otp_requested
from user_service.application.utils.otp_utils import (
    generate_otp_code,
    generate_otp_secret,
)
from user_service.presentation.http.v1.schemas.user import UserResponse


class ResendOtpUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.event_publisher = event_publisher

    async def __call__(self, user: UserResponse) -> bool:
        otp_secret = await self.user_repository.get_otp_secret(user)

        if not otp_secret:
            otp_secret = generate_otp_secret()
            async with self.tx_manager:
                await self.user_repository.set_otp_secret(user, otp_secret)
                await self.tx_manager.commit()

        otp_code = generate_otp_code(otp_secret)
        await _publish_otp_requested(self.event_publisher, user, otp_code)
        return True

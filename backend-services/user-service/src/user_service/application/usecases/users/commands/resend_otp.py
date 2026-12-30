from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.ports.security import OtpService
from user_service.domain.users.entities import User


class ResendOtpUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        otp_service: OtpService,
    ) -> None:
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.publisher = publisher
        self.otp_service = otp_service

    async def __call__(self, user: User) -> bool:
        otp_secret = await self.user_repository.get_otp_secret(user.id)
        should_update_secret = otp_secret is None

        if otp_secret is None:
            otp_secret = self.otp_service.generate_secret()

        otp_code = self.otp_service.generate_code(otp_secret)

        async with self.tx_manager:
            if should_update_secret:
                user.set_otp_secret(otp_secret)
                await self.user_repository.set_otp_secret(user, otp_secret)
            await self._publish_otp_requested(user, otp_code)
            await self.tx_manager.commit()

        return True

    async def _publish_otp_requested(
        self,
        user: User,
        otp_code: str,
    ) -> None:
        await self.publisher.publish(
            event=EventType.OTP_REQUESTED,
            payload=self._otp_requested_payload(user, otp_code),
        )

    @staticmethod
    def _otp_requested_payload(
        user: User,
        otp_code: str,
    ) -> dict[str, str]:
        return {
            "user_id": str(user.id),
            "email": user.email,
            "otp_code": otp_code,
        }

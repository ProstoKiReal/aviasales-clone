from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.dtos import (
    AccessTokenDTO,
    LoginUserCommand,
)
from user_service.application.usecases.users.errors import InvalidCredentialsError
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils
from user_service.domain.users.entities import User


class LoginUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        jwt_utils: JWTUtils,
        otp_utils: OTPUtils,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.publisher = publisher
        self.jwt_utils = jwt_utils
        self.otp_utils = otp_utils

    async def __call__(self, command: LoginUserCommand) -> AccessTokenDTO:
        user = await self.user_repository.get_user_by_email(command.email)
        if user is None or not self.jwt_utils.validate_password(
            command.password,
            user.password_hash,
        ):
            raise InvalidCredentialsError()

        otp_secret = self.otp_utils.generate_otp_secret()
        otp_code = self.otp_utils.generate_otp_code(otp_secret)

        async with self.tx_manager:
            await self.user_repository.set_otp_secret(user, otp_secret)
            await self._publish_otp_requested(user, otp_code)
            await self.tx_manager.commit()

        return AccessTokenDTO(
            access_token=self.jwt_utils.create_access_token(
                {"sub": str(user.id)},
                5,
                token_type="otp",
            ),
        )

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

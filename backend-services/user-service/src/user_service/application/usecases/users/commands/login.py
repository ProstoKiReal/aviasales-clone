from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.common import _publish_otp_requested
from user_service.application.usecases.users.dtos import (
    AccessTokenDTO,
    LoginUserCommand,
)
from user_service.application.usecases.users.errors import InvalidCredentialsError
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils


class LoginUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        event_publisher: EventPublisher,
        jwt_utils: JWTUtils,
        otp_utils: OTPUtils,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.event_publisher = event_publisher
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
            await self.tx_manager.commit()

        await _publish_otp_requested(self.event_publisher, user, otp_code)

        return AccessTokenDTO(
            access_token=self.jwt_utils.create_access_token(
                {"sub": str(user.id)},
                5,
            ),
        )

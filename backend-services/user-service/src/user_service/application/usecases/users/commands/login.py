from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.ports.security import (
    OtpService,
    PasswordHasher,
    TokenService,
)
from user_service.application.usecases.users.dtos import (
    AccessTokenDTO,
    LoginUserCommand,
)
from user_service.application.usecases.users.errors import InvalidCredentialsError
from user_service.domain.users.entities import User


class LoginUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
        token_service: TokenService,
        otp_service: OtpService,
        password_hasher: PasswordHasher,
    ) -> None:
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.publisher = publisher
        self.token_service = token_service
        self.otp_service = otp_service
        self.password_hasher = password_hasher

    async def __call__(self, command: LoginUserCommand) -> AccessTokenDTO:
        user = await self.user_repository.get_user_by_email(command.email)
        if user is None or not self.password_hasher.verify(
            command.password,
            user.password_hash,
        ):
            raise InvalidCredentialsError()

        otp_secret = self.otp_service.generate_secret()
        otp_code = self.otp_service.generate_code(otp_secret)

        async with self.tx_manager:
            user.set_otp_secret(otp_secret)
            await self.user_repository.set_otp_secret(user, otp_secret)
            await self._publish_otp_requested(user, otp_code)
            await self.tx_manager.commit()

        return AccessTokenDTO(
            access_token=self.token_service.create_access_token(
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

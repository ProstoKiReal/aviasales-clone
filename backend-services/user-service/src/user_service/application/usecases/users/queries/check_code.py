from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.security import OtpService, TokenService
from user_service.application.usecases.users.dtos import (
    CheckCodeCommand,
    TokenPairDTO,
)
from user_service.application.usecases.users.errors import InvalidOtpCodeError
from user_service.domain.users.entities import User


class CheckCodeUseCase:
    def __init__(
        self,
        user_repository: UserRepository,
        token_service: TokenService,
        otp_service: OtpService,
    ) -> None:
        self.user_repository = user_repository
        self.token_service = token_service
        self.otp_service = otp_service

    async def __call__(
        self,
        user: User,
        command: CheckCodeCommand,
    ) -> TokenPairDTO:
        otp_secret = await self.user_repository.get_otp_secret(user.id)

        if otp_secret is None or not self.otp_service.verify_code(
            command.otp_code,
            otp_secret,
        ):
            raise InvalidOtpCodeError()

        return self.token_service.create_token_pair(user.id)

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.dtos import (
    CheckCodeCommand,
    TokenPairDTO,
)
from user_service.application.usecases.users.errors import InvalidOtpCodeError
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils
from user_service.domain.users.entities import User


class CheckCodeUseCase:
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
        otp_utils: OTPUtils,
    ):
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils
        self.otp_utils = otp_utils

    async def __call__(
        self,
        user: User,
        command: CheckCodeCommand,
    ) -> TokenPairDTO:
        otp_secret = await self.user_repository.get_otp_secret(user.id)

        if not self.otp_utils.verify_otp_code(
            command.otp_code,
            otp_secret,
        ):
            raise InvalidOtpCodeError()

        return self.jwt_utils.create_token_pair(user.id)

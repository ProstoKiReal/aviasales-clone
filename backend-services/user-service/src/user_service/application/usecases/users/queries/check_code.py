from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import (
    OTPCode,
    TokenPair,
    UserResponse,
)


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
        user: UserResponse,
        otp_code: OTPCode,
    ) -> TokenPair:
        otp_secret = await self.user_repository.get_otp_secret(user)

        if not self.otp_utils.verify_otp_code(otp_code.otp_code, otp_secret):
            raise ValueError("Not valid code")

        return self.jwt_utils.create_token_pair(user.id)

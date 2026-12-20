from user_service.application.usecases.users.common import _create_token_pair
from user_service.application.utils.otp_utils import verify_otp_code
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import (
    OTPCode,
    TokenPair,
    UserResponse,
)


class CheckCodeUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def __call__(
        self,
        user: UserResponse,
        otp_code: OTPCode,
    ) -> TokenPair:
        otp_secret = await self.user_repository.get_otp_secret(user)

        if not verify_otp_code(otp_code.otp_code, otp_secret):
            raise ValueError("Not valid code")

        return _create_token_pair(user.id)

from user_service.application.usecases.users.common import _create_token_pair
from user_service.application.utils.jwt_utils import decode_jwt
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import RefreshToken, TokenPair


class RefreshTokenUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def __call__(self, payload: RefreshToken) -> TokenPair:
        try:
            payload = decode_jwt(payload.refresh_token)
        except Exception as exc:
            raise ValueError("Invalid token") from exc
        user_id = int(payload.get("sub"))

        if not user_id:
            raise ValueError("Invalid token payload")
        user = await self.user_repository.get(user_id)

        if not user:
            raise LookupError("User not found")
        return _create_token_pair(user.id)

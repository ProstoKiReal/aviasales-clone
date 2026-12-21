from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import RefreshToken, TokenPair


class RefreshTokenUseCase:
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ):
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils

    async def __call__(self, payload: RefreshToken) -> TokenPair:
        try:
            payload = self.jwt_utils.decode_jwt(payload.refresh_token)
        except Exception as exc:
            raise ValueError("Invalid token") from exc
        user_id = int(payload.get("sub"))

        if not user_id:
            raise ValueError("Invalid token payload")
        user = await self.user_repository.get(user_id)

        if not user:
            raise LookupError("User not found")
        return self.jwt_utils.create_token_pair(user.id)

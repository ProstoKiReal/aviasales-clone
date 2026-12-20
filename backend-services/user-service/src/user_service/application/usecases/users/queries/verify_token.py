from user_service.application.usecases.users.common import _to_user_response
from user_service.application.utils.jwt_utils import decode_jwt
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import UserResponse


class VerifyTokenUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def __call__(self, token: str) -> UserResponse | None:
        try:
            payload = decode_jwt(token)
            user_id = int(payload.get("sub"))
            if not user_id:
                return None
            user = await self.user_repository.get(user_id)
            if not user:
                return None

            return _to_user_response(user)
        except Exception:
            return None

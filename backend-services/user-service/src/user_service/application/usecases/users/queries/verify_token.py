import uuid

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import InvalidTokenPayloadError
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.entities import User


class VerifyTokenUseCase:
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ):
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils

    async def __call__(self, token: str) -> User | None:
        try:
            payload = self.jwt_utils.decode_jwt(token)
        except TokenDecodeError:
            return None

        raw_user_id = payload.get("sub")
        if not raw_user_id:
            return None

        try:
            user_id = uuid.UUID(str(raw_user_id))
        except ValueError as exc:
            raise InvalidTokenPayloadError() from exc

        return await self.user_repository.get(user_id)

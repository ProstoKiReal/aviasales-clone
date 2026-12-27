import uuid

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.dtos import (
    RefreshTokenCommand,
    TokenPairDTO,
)
from user_service.application.usecases.users.errors import (
    InvalidTokenError,
    InvalidTokenPayloadError,
    UserNotFoundError,
)
from user_service.application.utils.jwt_utils import JWTUtils


class RefreshTokenUseCase:
    def __init__(
        self,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ):
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils

    async def __call__(self, command: RefreshTokenCommand) -> TokenPairDTO:
        try:
            payload = self.jwt_utils.decode_jwt(command.refresh_token)
        except Exception as exc:
            raise InvalidTokenError() from exc

        raw_user_id = payload.get("sub")
        if not raw_user_id:
            raise InvalidTokenPayloadError()
        try:
            user_id = uuid.UUID(str(raw_user_id))
        except ValueError as exc:
            raise InvalidTokenPayloadError() from exc

        user = await self.user_repository.get(user_id)
        if not user:
            raise UserNotFoundError()

        return self.jwt_utils.create_token_pair(user.id)

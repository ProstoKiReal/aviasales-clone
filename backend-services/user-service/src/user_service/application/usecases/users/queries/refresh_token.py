import uuid

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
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
        token_blacklist_repository: TokenBlacklistRepository,
    ):
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils
        self.token_blacklist_repository = token_blacklist_repository

    async def __call__(self, command: RefreshTokenCommand) -> TokenPairDTO:
        try:
            payload = self.jwt_utils.decode_jwt(command.refresh_token)
        except TokenDecodeError as exc:
            raise InvalidTokenError() from exc

        if payload.get("token_type") != "refresh":
            raise InvalidTokenError()

        if await self.token_blacklist_repository.contains(command.refresh_token):
            raise InvalidTokenError()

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

        ttl_seconds = self.jwt_utils.get_remaining_ttl_seconds(payload)
        if ttl_seconds > 0:
            await self.token_blacklist_repository.add(
                command.refresh_token,
                ttl_seconds,
            )

        return self.jwt_utils.create_token_pair(user.id)

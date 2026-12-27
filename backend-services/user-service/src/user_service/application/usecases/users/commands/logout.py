from datetime import UTC, datetime

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.usecases.users.dtos import LogoutCommand
from user_service.application.utils.jwt_utils import JWTUtils


class LogoutUseCase:
    def __init__(
        self,
        jwt_utils: JWTUtils,
        token_blacklist_repository: TokenBlacklistRepository,
    ):
        self.jwt_utils = jwt_utils
        self.token_blacklist_repository = token_blacklist_repository

    async def __call__(self, command: LogoutCommand) -> None:
        await self._blacklist_token(command.access_token)
        await self._blacklist_token(command.refresh_token)

    async def _blacklist_token(self, token: str | None) -> None:
        if not token:
            return

        try:
            payload = self.jwt_utils.decode_jwt(token)
        except TokenDecodeError:
            return

        exp = payload.get("exp")
        if not isinstance(exp, (int, float)):
            return

        ttl_seconds = int(exp - datetime.now(UTC).timestamp())
        if ttl_seconds > 0:
            await self.token_blacklist_repository.add(token, ttl_seconds)

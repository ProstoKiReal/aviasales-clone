from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.ports.security import TokenService
from user_service.application.usecases.users.dtos import LogoutCommand


class LogoutUseCase:
    def __init__(
        self,
        token_service: TokenService,
        token_blacklist_repository: TokenBlacklistRepository,
    ) -> None:
        self.token_service = token_service
        self.token_blacklist_repository = token_blacklist_repository

    async def __call__(self, command: LogoutCommand) -> None:
        await self._blacklist_token(command.access_token)
        await self._blacklist_token(command.refresh_token)

    async def _blacklist_token(self, token: str | None) -> None:
        if not token:
            return

        try:
            payload = self.token_service.decode_jwt(token)
        except TokenDecodeError:
            return

        ttl_seconds = self.token_service.get_remaining_ttl_seconds(payload)
        if ttl_seconds > 0:
            await self.token_blacklist_repository.add(token, ttl_seconds)

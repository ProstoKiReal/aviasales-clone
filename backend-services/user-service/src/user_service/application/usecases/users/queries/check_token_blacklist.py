from user_service.application.ports.cache import TokenBlacklistRepository


class CheckTokenBlacklistUseCase:
    def __init__(
        self,
        token_blacklist_repository: TokenBlacklistRepository,
    ) -> None:
        self.token_blacklist_repository = token_blacklist_repository

    async def __call__(self, token: str) -> bool:
        return await self.token_blacklist_repository.contains(token)

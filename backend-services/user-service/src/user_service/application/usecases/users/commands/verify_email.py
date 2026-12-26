from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import UserNotFoundError


class VerifyEmailUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository

    async def __call__(self, token: str) -> bool:
        user = await self.user_repository.get_user_by_email_token(token)
        if user is None:
            raise UserNotFoundError()
        async with self.tx_manager:
            await self.user_repository.set_is_verify_user(user, token)
            await self.tx_manager.commit()
            return True

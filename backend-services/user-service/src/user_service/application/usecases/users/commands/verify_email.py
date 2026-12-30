import uuid

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import (
    EmailVerificationTokenExpiredError,
    UserNotFoundError,
)


class VerifyEmailUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        token_ttl_minutes: int,
    ) -> None:
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.token_ttl_minutes = token_ttl_minutes

    async def __call__(self, token: uuid.UUID) -> bool:
        user = await self.user_repository.get_user_by_email_token(token)
        if user is None or user.email_verified:
            raise UserNotFoundError()

        if user.is_email_verification_token_expired(self.token_ttl_minutes):
            raise EmailVerificationTokenExpiredError()

        async with self.tx_manager:
            user.verify_email()
            updated = await self.user_repository.update(
                user.id,
                user,
            )
            if updated is None:
                raise UserNotFoundError()

            await self.tx_manager.commit()

        return True

import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import (
    EmailVerificationTokenExpiredError,
    UserNotFoundError,
)
from user_service.setup.config import Config


class VerifyEmailUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        config: Config,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.config = config

    async def __call__(self, token: uuid.UUID) -> bool:
        user = await self.user_repository.get_user_by_email_token(token)
        if user is None or user.email_verified:
            raise UserNotFoundError()

        expires_at = user.token_issued_at + timedelta(
            minutes=self.config.email.TOKEN_TTL_MINUTES,
        )
        if expires_at < datetime.now(UTC):
            raise EmailVerificationTokenExpiredError()

        async with self.tx_manager:
            verified_user = replace(
                user,
                email_verified=True,
                token=uuid.uuid4(),
            )
            updated = await self.user_repository.update(
                user.id,
                verified_user,
            )
            if updated is None:
                raise UserNotFoundError()

            await self.tx_manager.commit()

        return True

import uuid
from dataclasses import replace
from datetime import UTC, datetime

from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.errors import (
    EmailAlreadyVerifiedError,
    UserNotFoundError,
)
from user_service.domain.users.entities import User


class ResendVerificationEmailUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        publisher: EventPublisher,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.publisher = publisher

    async def __call__(self, user: User) -> bool:
        if user.email_verified:
            raise EmailAlreadyVerifiedError()

        async with self.tx_manager:
            updated_user = replace(
                user,
                token=uuid.uuid4(),
                token_issued_at=datetime.now(UTC),
            )
            updated = await self.user_repository.update(user.id, updated_user)
            if updated is None:
                raise UserNotFoundError()

            await self.publisher.publish(
                event=EventType.USER_REGISTERED,
                payload=self._verification_payload(updated),
            )
            await self.tx_manager.commit()

        return True

    @staticmethod
    def _verification_payload(user: User) -> dict[str, str]:
        return {
            "user_id": str(user.id),
            "email": user.email,
            "username": user.username,
            "verification_token": str(user.token),
        }

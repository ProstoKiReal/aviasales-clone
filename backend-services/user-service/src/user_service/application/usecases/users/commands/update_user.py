import uuid
from dataclasses import replace
from datetime import UTC, datetime

from user_service.application.permissions import ensure_user_access
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.dtos import UpdateUserCommand
from user_service.application.usecases.users.errors import UserNotFoundError
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.domain.users.entities import User
from user_service.domain.users.errors import EmailAlreadyExistsError
from user_service.domain.users.value_objects import Password


class UpdateUserUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        jwt_utils: JWTUtils,
    ):
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.jwt_utils = jwt_utils

    async def __call__(
        self,
        user_id: uuid.UUID,
        command: UpdateUserCommand,
        user: User,
    ) -> User:
        ensure_user_access(user_id, user)

        async with self.tx_manager:
            existing_user = await self.user_repository.get(user_id)
            if existing_user is None:
                raise UserNotFoundError()
            if command.email is not None:
                user_by_email = await self.user_repository.get_user_by_email(
                    command.email,
                )
                if user_by_email is not None and user_by_email.id != user_id:
                    raise EmailAlreadyExistsError()
            updated = await self.user_repository.update(
                user_id,
                self._to_user(existing_user, command),
            )
            if not updated:
                raise UserNotFoundError()
            await self.tx_manager.commit()

        return updated

    def _to_user(
        self,
        user: User,
        command: UpdateUserCommand,
    ) -> User:
        changes: dict[str, str | bool | uuid.UUID | datetime] = {}
        if command.username is not None:
            changes["username"] = command.username
        if command.email is not None and command.email != user.email:
            changes["email"] = command.email
            changes["email_verified"] = False
            changes["token"] = uuid.uuid4()
            changes["token_issued_at"] = datetime.now(UTC)
        elif command.email is not None:
            changes["email"] = command.email
        if command.password is not None:
            password = Password(command.password, user.role)
            changes["password_hash"] = self.jwt_utils.hash_password(
                password.value,
            )
        return replace(user, **changes)

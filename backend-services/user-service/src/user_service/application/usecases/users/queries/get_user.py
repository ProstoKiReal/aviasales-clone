import uuid

from user_service.application.permissions import require_roles
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import UserNotFoundError
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


class GetUserUseCase:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    @require_roles([UserRole.ADMIN])
    async def __call__(
        self,
        user_id: uuid.UUID,
        user: User,
    ) -> User:
        found_user = await self.user_repository.get(user_id)
        if not found_user:
            raise UserNotFoundError()
        return found_user

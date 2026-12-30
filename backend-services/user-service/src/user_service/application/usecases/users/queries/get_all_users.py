from user_service.application.permissions import require_roles
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import UsersNotFoundError
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


class GetAllUsersUseCase:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    @require_roles([UserRole.ADMIN])
    async def __call__(
        self,
        user: User,
        offset: int = 0,
        limit: int = 20,
    ) -> list[User]:
        users = await self.user_repository.get_all(offset, limit)
        if not users:
            raise UsersNotFoundError()
        return users

from user_service.application.permissions import require_roles
from user_service.domain.users.value_objects import UserRole
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import UserResponse


class GetAllUsersUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    @require_roles([UserRole.ADMIN])
    async def __call__(
        self,
        user: UserResponse,
        offset: int = 0,
        limit: int = 20,
    ):
        users = await self.user_repository.get_all(offset, limit)
        if not users:
            raise ValueError("Not a single user was found")
        return users

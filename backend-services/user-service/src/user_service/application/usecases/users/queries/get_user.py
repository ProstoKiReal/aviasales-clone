from user_service.application.permissions import require_roles
from user_service.application.usecases.users.common import _to_user_response
from user_service.domain.users.value_objects import UserRole
from user_service.application.ports.database.repositories import UserRepository
from user_service.presentation.http.v1.schemas.user import UserResponse


class GetUserUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    @require_roles([UserRole.ADMIN])
    async def __call__(
        self,
        user_id: int,
        user: UserResponse,
    ) -> UserResponse:
        found_user = await self.user_repository.get(user_id)
        if not found_user:
            raise ValueError("User not found")
        return _to_user_response(found_user)

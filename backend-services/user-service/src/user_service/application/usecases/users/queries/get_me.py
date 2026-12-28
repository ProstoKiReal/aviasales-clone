import uuid

from user_service.application.permissions import ensure_user_access
from user_service.domain.users.entities import User


class GetMeUseCase:
    async def __call__(
        self,
        user_id: uuid.UUID,
        current_user: User,
    ) -> User:
        ensure_user_access(user_id, current_user)
        return current_user

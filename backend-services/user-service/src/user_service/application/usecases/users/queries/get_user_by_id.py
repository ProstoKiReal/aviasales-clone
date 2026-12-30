import uuid

from user_service.application.ports.database.repositories import UserRepository
from user_service.domain.users.entities import User


class GetUserByIdUseCase:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    async def __call__(self, user_id: uuid.UUID) -> User | None:
        return await self.user_repository.get(user_id)

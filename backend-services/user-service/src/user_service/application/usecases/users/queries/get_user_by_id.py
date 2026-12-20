from user_service.application.ports.database.repositories import UserRepository


class GetUserByIdUseCase:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    async def __call__(self, user_id: int):
        return await self.user_repository.get(user_id)

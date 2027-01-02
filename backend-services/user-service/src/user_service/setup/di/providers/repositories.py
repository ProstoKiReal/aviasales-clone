from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import (
    ProfileRepository,
    UserRepository,
)
from user_service.infrastructure.database.repositories import (
    AlchemyProfileRepository,
    AlchemyUserRepository,
)
from user_service.infrastructure.database.tx_manager import AlchemyTXManager


class RepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_user_repository(self, session: AsyncSession) -> UserRepository:
        return AlchemyUserRepository(session)

    @provide
    def get_profile_repository(self, session: AsyncSession) -> ProfileRepository:
        return AlchemyProfileRepository(session)

    @provide
    def get_tx_manager(self, session: AsyncSession) -> TXManager:
        return AlchemyTXManager(session)

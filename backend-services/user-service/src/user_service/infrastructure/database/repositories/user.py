import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.ports.database.repositories import UserRepository
from user_service.domain.users.entities import User
from user_service.infrastructure.database.models.user import UserModel


class AlchemyUserRepository(UserRepository):
    def __init__(
        self,
        session: AsyncSession,
    ):
        self.session = session

    async def create(self, user_data: User) -> User:
        user = self._to_model(user_data)
        self.session.add(user)
        await self.session.flush()
        return user_data

    async def get(self, user_id: uuid.UUID) -> User | None:
        query = select(UserModel).where(UserModel.id == user_id)
        res = await self.session.execute(query)
        return self._to_domain(res.scalar_one_or_none())

    async def get_all(
        self,
        offset: int = 0,
        limit: int = 20,
    ) -> list[User]:
        query = select(UserModel).offset(offset).limit(limit)
        res = await self.session.execute(query)
        return [
            domain_user
            for model in res.scalars().all()
            if (domain_user := self._to_domain(model)) is not None
        ]

    async def update(
        self,
        user_id: uuid.UUID,
        user_data: User,
    ) -> User | None:
        model = await self.session.get(UserModel, user_id)
        if model is None:
            return None
        model.username = user_data.username
        model.email = user_data.email
        model.password_hash = user_data.password_hash
        model.role = user_data.role
        model.email_verified = user_data.email_verified
        model.token = user_data.token
        model.otp_secret = user_data.otp_secret
        self.session.add(model)
        return self._to_domain(model)

    async def get_user_by_email(self, email: str) -> User | None:
        query = select(UserModel).where(UserModel.email == email)
        res = await self.session.execute(query)
        return self._to_domain(res.scalar_one_or_none())

    async def get_user_by_email_token(self, token: str) -> User | None:
        query = select(UserModel).where(UserModel.token == token)
        res = await self.session.execute(query)
        return self._to_domain(res.scalar_one_or_none())

    async def set_is_verify_user(
        self,
        user_data: User,
        token: str,
    ) -> User:
        user = self._to_model(user_data)
        user.email_verified = True
        self.session.add(user)
        return self._to_domain(user)

    async def set_otp_secret(
        self,
        user_data: User,
        otp_secret: str | None,
    ) -> None:
        user = self._to_model(user_data)
        user.otp_secret = otp_secret
        self.session.add(user)

    async def get_otp_secret(self, user_id: uuid.UUID) -> str | None:
        query = select(UserModel.otp_secret).where(UserModel.id == user_id)
        res = await self.session.execute(query)
        return str(res.scalar_one_or_none())

    @staticmethod
    def _to_domain(model: UserModel | None) -> User | None:
        if model is None:
            return None

        return User(
            id=model.id,
            username=model.username,
            email=model.email,
            password_hash=model.password_hash,
            role=model.role,
            email_verified=model.email_verified,
            token=model.token,
            otp_secret=model.otp_secret,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_model(domain: User) -> UserModel:
        return UserModel(
            id=domain.id,
            username=domain.username,
            email=domain.email,
            password_hash=domain.password_hash,
            role=domain.role,
            email_verified=domain.email_verified,
            token=domain.token,
            otp_secret=domain.otp_secret,
            created_at=domain.created_at,
            updated_at=domain.updated_at,
        )

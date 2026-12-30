import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.ports.database.repositories import UserRepository
from user_service.domain.users.entities import User
from user_service.infrastructure.database.models.user import UserModel, users_table


class AlchemyUserRepository(UserRepository):
    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    async def create(self, user_data: User) -> User:
        user = self._to_model(user_data)
        self.session.add(user)
        await self.session.flush()
        return user_data

    async def get(self, user_id: uuid.UUID) -> User | None:
        query = select(UserModel).where(users_table.c.id == user_id)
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
        model.token_issued_at = user_data.token_issued_at
        model.otp_secret = user_data.otp_secret
        self.session.add(model)
        return self._to_domain(model)

    async def get_user_by_email(self, email: str) -> User | None:
        query = select(UserModel).where(users_table.c.email == email)
        res = await self.session.execute(query)
        return self._to_domain(res.scalar_one_or_none())

    async def get_user_by_email_token(
        self,
        token: uuid.UUID,
    ) -> User | None:
        query = select(UserModel).where(users_table.c.token == token)
        res = await self.session.execute(query)
        return self._to_domain(res.scalar_one_or_none())

    async def set_otp_secret(
        self,
        user_data: User,
        otp_secret: str | None,
    ) -> None:
        query = (
            update(UserModel).where(users_table.c.id == user_data.id).values(otp_secret=otp_secret)
        )
        await self.session.execute(query)

    async def get_otp_secret(self, user_id: uuid.UUID) -> str | None:
        query = select(users_table.c.otp_secret).where(users_table.c.id == user_id)
        res = await self.session.execute(query)
        return res.scalar_one_or_none()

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
            token_issued_at=model.token_issued_at,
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
            token_issued_at=domain.token_issued_at,
            otp_secret=domain.otp_secret,
            created_at=domain.created_at,
            updated_at=domain.updated_at,
        )

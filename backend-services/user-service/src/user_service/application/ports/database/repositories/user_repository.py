import uuid
from typing import Protocol

from user_service.domain.users.entities import User


class UserRepository(Protocol):
    async def create(
        self,
        user_data: User,
    ) -> User: ...

    async def get(self, user_id: uuid.UUID) -> User | None: ...

    async def get_user_by_email_token(
        self,
        token: uuid.UUID,
    ) -> User | None: ...

    async def get_all(
        self,
        offset: int = 0,
        limit: int = 20,
    ) -> list[User]: ...

    async def update(
        self,
        user_id: uuid.UUID,
        user_data: User,
    ) -> User | None: ...

    async def get_user_by_email(self, email: str) -> User | None: ...

    async def set_otp_secret(
        self,
        user_data: User,
        otp_secret: str | None,
    ) -> None: ...

    async def get_otp_secret(self, user_id: uuid.UUID) -> str | None: ...

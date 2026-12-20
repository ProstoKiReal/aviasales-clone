from typing import Protocol

from user_service.infrastructure.database.models import User
from user_service.presentation.http.v1.schemas.user import UserCreate, UserUpdate


class UserRepository(Protocol):
    async def create(
        self,
        user_data: UserCreate,
    ) -> User: ...

    async def get(self, user_id: int) -> User: ...

    async def get_user_by_email_token(self, token: str) -> User | None: ...

    async def get_all(
        self,
        offset: int = 0,
        limit: int = 20,
    ) -> list[User]: ...

    async def update(self, user_id: int, user_data: UserUpdate) -> User | None: ...

    async def get_user_by_email(self, email: str) -> User | None: ...

    async def set_is_verify_user(self, user: User, token: str) -> User: ...

    async def set_otp_secret(self, user: User, otp_secret: str | None): ...

    async def get_otp_secret(self, user: User) -> str | None: ...

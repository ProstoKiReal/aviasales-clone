from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UsersNotFoundError,
)
from user_service.application.usecases.users.queries.get_all_users import (
    GetAllUsersUseCase,
)
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


def _make_user(role: UserRole) -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        role=role,
    )


async def test_get_all_users_returns_users_for_admin():
    repository = AsyncMock(spec=UserRepository)
    admin = _make_user(UserRole.ADMIN)
    users = [admin, _make_user(UserRole.USER)]
    repository.get_all.return_value = users
    usecase = GetAllUsersUseCase(repository)

    result = await usecase(admin)

    assert result == users
    repository.get_all.assert_awaited_once_with(0, 20)


async def test_get_all_users_raises_when_empty():
    repository = AsyncMock(spec=UserRepository)
    repository.get_all.return_value = []
    usecase = GetAllUsersUseCase(repository)

    with pytest.raises(UsersNotFoundError):
        await usecase(_make_user(UserRole.ADMIN))


async def test_get_all_users_rejects_non_admin():
    repository = AsyncMock(spec=UserRepository)
    usecase = GetAllUsersUseCase(repository)

    with pytest.raises(ForbiddenError):
        await usecase(_make_user(UserRole.USER))

    repository.get_all.assert_not_awaited()

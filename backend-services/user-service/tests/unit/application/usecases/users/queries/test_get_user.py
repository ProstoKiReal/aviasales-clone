import uuid
from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UserNotFoundError,
)
from user_service.application.usecases.users.queries.get_user import GetUserUseCase
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


def _make_user(role: UserRole) -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        role=role,
    )


async def test_get_user_returns_found_user_for_admin():
    repository = AsyncMock(spec=UserRepository)
    admin = _make_user(UserRole.ADMIN)
    found = _make_user(UserRole.USER)
    repository.get.return_value = found
    usecase = GetUserUseCase(repository)

    result = await usecase(found.id, admin)

    assert result == found
    repository.get.assert_awaited_once_with(found.id)


async def test_get_user_raises_not_found():
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = None
    usecase = GetUserUseCase(repository)
    admin = _make_user(UserRole.ADMIN)

    with pytest.raises(UserNotFoundError):
        await usecase(uuid.uuid4(), admin)


async def test_get_user_rejects_non_admin():
    repository = AsyncMock(spec=UserRepository)
    usecase = GetUserUseCase(repository)

    with pytest.raises(ForbiddenError):
        await usecase(uuid.uuid4(), _make_user(UserRole.USER))

    repository.get.assert_not_awaited()

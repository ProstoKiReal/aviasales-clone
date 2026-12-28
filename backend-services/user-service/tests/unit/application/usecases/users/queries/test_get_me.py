import uuid

import pytest

from user_service.application.usecases.users.errors import ForbiddenError
from user_service.application.usecases.users.queries.get_me import GetMeUseCase
from user_service.domain.users.entities import User


async def test_get_me_returns_current_user():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    usecase = GetMeUseCase()

    result = await usecase(user.id, user)

    assert result == user


async def test_get_me_rejects_foreign_user():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    usecase = GetMeUseCase()

    with pytest.raises(ForbiddenError):
        await usecase(uuid.uuid4(), user)

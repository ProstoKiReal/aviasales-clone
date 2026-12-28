import uuid
from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.errors import (
    InvalidTokenPayloadError,
)
from user_service.application.usecases.users.queries.verify_token import (
    VerifyTokenUseCase,
)
from user_service.domain.users.entities import User


async def test_verify_token_returns_user(jwt_utils):
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = user
    usecase = VerifyTokenUseCase(repository, jwt_utils)
    token = jwt_utils.create_access_token({"sub": str(user.id)})

    result = await usecase(token)

    assert result == user
    repository.get.assert_awaited_once_with(user.id)


async def test_verify_token_returns_none_for_invalid_token(jwt_utils):
    repository = AsyncMock(spec=UserRepository)
    usecase = VerifyTokenUseCase(repository, jwt_utils)

    assert await usecase("invalid-token") is None
    repository.get.assert_not_awaited()


async def test_verify_token_returns_none_without_sub(jwt_utils):
    repository = AsyncMock(spec=UserRepository)
    usecase = VerifyTokenUseCase(repository, jwt_utils)
    token = jwt_utils.create_access_token({})

    assert await usecase(token) is None
    repository.get.assert_not_awaited()


async def test_verify_token_returns_none_for_unknown_user(jwt_utils):
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = None
    usecase = VerifyTokenUseCase(repository, jwt_utils)
    token = jwt_utils.create_access_token({"sub": str(uuid.uuid4())})

    assert await usecase(token) is None


async def test_verify_token_rejects_invalid_sub(jwt_utils):
    repository = AsyncMock(spec=UserRepository)
    usecase = VerifyTokenUseCase(repository, jwt_utils)
    token = jwt_utils.create_access_token({"sub": "not-a-uuid"})

    with pytest.raises(InvalidTokenPayloadError):
        await usecase(token)



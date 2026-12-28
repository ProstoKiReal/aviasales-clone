import uuid
from dataclasses import replace
from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.commands.update_user import (
    UpdateUserUseCase,
)
from user_service.application.usecases.users.dtos import UpdateUserCommand
from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UserNotFoundError,
)
from user_service.domain.users.entities import User
from user_service.domain.users.errors import EmailAlreadyExistsError
from user_service.domain.users.value_objects import UserRole


def _make_user(role: UserRole = UserRole.USER) -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="old-hash",
        role=role,
        email_verified=True,
    )


def _make_repository(user: User | None) -> AsyncMock:
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = user
    repository.get_user_by_email.return_value = None
    repository.update.side_effect = lambda _user_id, user_data: user_data
    return repository


async def test_update_user_rejects_foreign_user(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    with pytest.raises(ForbiddenError):
        await usecase(uuid.uuid4(), UpdateUserCommand(username="new"), user)

    repository.get.assert_not_awaited()


async def test_update_user_raises_not_found(jwt_utils):
    user = _make_user()
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        _make_repository(None),
        jwt_utils,
    )

    with pytest.raises(UserNotFoundError):
        await usecase(user.id, UpdateUserCommand(username="new"), user)


async def test_update_user_rejects_foreign_email(jwt_utils):
    user = _make_user()
    other = replace(user, id=uuid.uuid4(), email="other@example.com")
    repository = _make_repository(user)
    repository.get_user_by_email.return_value = other
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    with pytest.raises(EmailAlreadyExistsError):
        await usecase(
            user.id,
            UpdateUserCommand(email=other.email),
            user,
        )


async def test_update_user_changes_email_and_resets_verification(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    tx_manager = AsyncMock(spec=TXManager)
    usecase = UpdateUserUseCase(tx_manager, repository, jwt_utils)

    updated = await usecase(
        user.id,
        UpdateUserCommand(email="new@example.com"),
        user,
    )

    assert updated.email == "new@example.com"
    assert updated.email_verified is False
    assert updated.token != user.token
    assert updated.token_issued_at > user.token_issued_at
    tx_manager.commit.assert_awaited_once()


async def test_update_user_updates_password(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    updated = await usecase(
        user.id,
        UpdateUserCommand(password="NewPassword1!"),
        user,
    )

    assert updated.password_hash != user.password_hash
    assert jwt_utils.validate_password("NewPassword1!", updated.password_hash)


async def test_update_user_updates_username_only(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    updated = await usecase(
        user.id,
        UpdateUserCommand(username="newname"),
        user,
    )

    assert updated.username == "newname"
    assert updated.email == user.email
    assert updated.password_hash == user.password_hash


async def test_update_user_raises_when_update_returns_none(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    repository.update.side_effect = None
    repository.update.return_value = None
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    with pytest.raises(UserNotFoundError):
        await usecase(user.id, UpdateUserCommand(username="new"), user)


async def test_update_user_keeps_same_email(jwt_utils):
    user = _make_user()
    repository = _make_repository(user)
    usecase = UpdateUserUseCase(
        AsyncMock(spec=TXManager),
        repository,
        jwt_utils,
    )

    updated = await usecase(
        user.id,
        UpdateUserCommand(email=user.email),
        user,
    )

    assert updated.email == user.email
    assert updated.email_verified is True

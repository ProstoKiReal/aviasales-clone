from unittest.mock import AsyncMock

import pytest

from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.commands.register import (
    RegisterUseCase,
)
from user_service.application.usecases.users.dtos import RegisterUserCommand
from user_service.domain.users.entities import User
from user_service.domain.users.errors import (
    EmailAlreadyExistsError,
    UserWeakPasswordError,
)


def _make_usecase(password_hasher, repository):
    tx_manager = AsyncMock(spec=TXManager)
    publisher = AsyncMock(spec=EventPublisher)
    usecase = RegisterUseCase(
        tx_manager,
        repository,
        publisher,
        password_hasher,
    )
    return usecase, publisher, tx_manager


async def test_register_creates_user_and_publishes_event(password_hasher):
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = None
    repository.create.side_effect = lambda user: user
    usecase, publisher, tx_manager = _make_usecase(password_hasher, repository)
    command = RegisterUserCommand(
        username="testuser",
        email="test@example.com",
        password="Password1!",
    )

    user = await usecase(command)

    assert user.username == command.username
    assert user.email == command.email
    assert user.password_hash != command.password
    repository.create.assert_awaited_once()
    publisher.publish.assert_awaited_once()
    assert publisher.publish.await_args.kwargs["event"] == EventType.USER_REGISTERED
    tx_manager.commit.assert_awaited_once()


async def test_register_rejects_duplicate_email(password_hasher):
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = User(
        username="existing",
        email="test@example.com",
        password_hash="hash",
    )
    usecase, publisher, _ = _make_usecase(password_hasher, repository)

    with pytest.raises(EmailAlreadyExistsError):
        await usecase(
            RegisterUserCommand(
                username="testuser",
                email="test@example.com",
                password="Password1!",
            ),
        )

    repository.create.assert_not_awaited()
    publisher.publish.assert_not_awaited()


async def test_register_rejects_weak_password(password_hasher):
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = None
    usecase, publisher, _ = _make_usecase(password_hasher, repository)

    with pytest.raises(UserWeakPasswordError):
        await usecase(
            RegisterUserCommand(
                username="testuser",
                email="test@example.com",
                password="weakpass",
            ),
        )

    repository.create.assert_not_awaited()
    publisher.publish.assert_not_awaited()

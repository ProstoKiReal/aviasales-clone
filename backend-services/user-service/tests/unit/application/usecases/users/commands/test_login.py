from unittest.mock import AsyncMock

import pytest

from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.commands.login import LoginUseCase
from user_service.application.usecases.users.dtos import LoginUserCommand
from user_service.application.usecases.users.errors import InvalidCredentialsError
from user_service.domain.users.entities import User
from user_service.infrastructure.security import (
    BcryptPasswordHasher,
    PyotpOtpService,
)


def _make_user(jwt_utils) -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash=BcryptPasswordHasher().hash("Password1!"),
    )


def _make_otp_utils() -> PyotpOtpService:
    return PyotpOtpService(ttl_seconds=300)


async def test_login_returns_otp_token_and_publishes_event(jwt_utils):
    user = _make_user(jwt_utils)
    tx_manager = AsyncMock(spec=TXManager)
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = user
    publisher = AsyncMock(spec=EventPublisher)
    usecase = LoginUseCase(
        tx_manager,
        repository,
        publisher,
        jwt_utils,
        _make_otp_utils(),
        BcryptPasswordHasher(),
    )

    result = await usecase(
        LoginUserCommand(email=user.email, password="Password1!"),
    )

    payload = jwt_utils.decode_jwt(result.access_token)
    assert payload["token_type"] == "otp"
    assert payload["sub"] == str(user.id)
    repository.set_otp_secret.assert_awaited_once()
    publisher.publish.assert_awaited_once()
    assert publisher.publish.await_args.kwargs["event"] == EventType.OTP_REQUESTED
    tx_manager.commit.assert_awaited_once()


async def test_login_rejects_unknown_user(jwt_utils):
    tx_manager = AsyncMock(spec=TXManager)
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = None
    publisher = AsyncMock(spec=EventPublisher)
    usecase = LoginUseCase(
        tx_manager,
        repository,
        publisher,
        jwt_utils,
        _make_otp_utils(),
        BcryptPasswordHasher(),
    )

    with pytest.raises(InvalidCredentialsError):
        await usecase(
            LoginUserCommand(
                email="unknown@example.com",
                password="Password1!",
            ),
        )

    publisher.publish.assert_not_awaited()


async def test_login_rejects_wrong_password(jwt_utils):
    user = _make_user(jwt_utils)
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email.return_value = user
    publisher = AsyncMock(spec=EventPublisher)
    usecase = LoginUseCase(
        AsyncMock(spec=TXManager),
        repository,
        publisher,
        jwt_utils,
        _make_otp_utils(),
        BcryptPasswordHasher(),
    )

    with pytest.raises(InvalidCredentialsError):
        await usecase(
            LoginUserCommand(
                email=user.email,
                password="WrongPassword1!",
            ),
        )

    publisher.publish.assert_not_awaited()

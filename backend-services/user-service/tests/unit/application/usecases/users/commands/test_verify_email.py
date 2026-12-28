import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.commands.verify_email import (
    VerifyEmailUseCase,
)
from user_service.application.usecases.users.errors import (
    EmailVerificationTokenExpiredError,
    UserNotFoundError,
)
from user_service.domain.users.entities import User


def _make_config(ttl_minutes: int = 60):
    return SimpleNamespace(
        email=SimpleNamespace(TOKEN_TTL_MINUTES=ttl_minutes),
    )


def _make_repository(user: User | None) -> AsyncMock:
    repository = AsyncMock(spec=UserRepository)
    repository.get_user_by_email_token.return_value = user
    repository.update.side_effect = lambda _user_id, user_data: user_data
    return repository


async def test_verify_email_success_rotates_token():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        created_at=now,
        updated_at=now,
    )
    repository = _make_repository(user)
    tx_manager = AsyncMock(spec=TXManager)
    usecase = VerifyEmailUseCase(tx_manager, repository, _make_config())

    result = await usecase(user.token)

    assert result is True
    repository.update.assert_awaited_once()
    updated = repository.update.await_args.args[1]
    assert updated.email_verified is True
    assert updated.token != user.token
    tx_manager.commit.assert_awaited_once()


async def test_verify_email_rejects_expired_token():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        created_at=now - timedelta(days=10),
        updated_at=now,
        token_issued_at=now - timedelta(minutes=61),
    )
    repository = _make_repository(user)
    usecase = VerifyEmailUseCase(
        AsyncMock(spec=TXManager),
        repository,
        _make_config(),
    )

    with pytest.raises(EmailVerificationTokenExpiredError):
        await usecase(user.token)

    repository.update.assert_not_awaited()


async def test_verify_email_rejects_unknown_token():
    repository = _make_repository(None)
    usecase = VerifyEmailUseCase(
        AsyncMock(spec=TXManager),
        repository,
        _make_config(),
    )

    with pytest.raises(UserNotFoundError):
        await usecase(uuid.uuid4())

    repository.update.assert_not_awaited()


async def test_verify_email_rejects_already_verified_user():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        email_verified=True,
    )
    repository = _make_repository(user)
    usecase = VerifyEmailUseCase(
        AsyncMock(spec=TXManager),
        repository,
        _make_config(),
    )

    with pytest.raises(UserNotFoundError):
        await usecase(user.token)

    repository.update.assert_not_awaited()


async def test_verify_email_raises_when_update_returns_none():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        created_at=now,
        updated_at=now,
    )
    repository = _make_repository(user)
    repository.update.side_effect = None
    repository.update.return_value = None
    usecase = VerifyEmailUseCase(
        AsyncMock(spec=TXManager),
        repository,
        _make_config(),
    )

    with pytest.raises(UserNotFoundError):
        await usecase(user.token)

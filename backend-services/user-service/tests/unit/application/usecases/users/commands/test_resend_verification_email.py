import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.commands.resend_verification_email import (
    ResendVerificationEmailUseCase,
)
from user_service.application.usecases.users.errors import (
    EmailAlreadyVerifiedError,
    UserNotFoundError,
)
from user_service.domain.users.entities import User


def _make_usecase():
    tx_manager = AsyncMock(spec=TXManager)
    repository = AsyncMock(spec=UserRepository)
    publisher = AsyncMock(spec=EventPublisher)
    repository.update.side_effect = lambda _user_id, user_data: user_data
    usecase = ResendVerificationEmailUseCase(tx_manager, repository, publisher)
    return usecase, tx_manager, repository, publisher


async def test_resend_verification_rotates_token_and_publishes_email():
    usecase, tx_manager, repository, publisher = _make_usecase()
    issued_at = datetime.now(UTC) - timedelta(days=2)
    old_token = uuid.uuid4()
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        email_verified=False,
        token=old_token,
        token_issued_at=issued_at,
    )

    result = await usecase(user)

    assert result is True
    repository.update.assert_awaited_once()
    updated = repository.update.await_args.args[1]
    assert updated.id == user.id
    assert updated.email_verified is False
    assert updated.token != old_token
    assert updated.token_issued_at > issued_at

    publisher.publish.assert_awaited_once()
    assert publisher.publish.await_args.kwargs["event"] == EventType.USER_REGISTERED
    assert publisher.publish.await_args.kwargs["payload"] == {
        "user_id": str(user.id),
        "email": user.email,
        "username": user.username,
        "verification_token": str(updated.token),
    }
    tx_manager.commit.assert_awaited_once()


async def test_resend_verification_rejects_verified_user():
    usecase, tx_manager, repository, publisher = _make_usecase()
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        email_verified=True,
    )

    with pytest.raises(EmailAlreadyVerifiedError):
        await usecase(user)

    repository.update.assert_not_awaited()
    publisher.publish.assert_not_awaited()
    tx_manager.commit.assert_not_awaited()


async def test_resend_verification_raises_when_update_returns_none():
    usecase, tx_manager, repository, publisher = _make_usecase()
    repository.update.side_effect = None
    repository.update.return_value = None
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )

    with pytest.raises(UserNotFoundError):
        await usecase(user)

    publisher.publish.assert_not_awaited()
    tx_manager.commit.assert_not_awaited()

from types import SimpleNamespace
from unittest.mock import AsyncMock

from user_service.application.events import EventType
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.ports.events import EventPublisher
from user_service.application.usecases.users.commands.resend_otp import (
    ResendOtpUseCase,
)
from user_service.application.utils.otp_utils import OTPUtils
from user_service.domain.users.entities import User


def _make_usecase():
    tx_manager = AsyncMock(spec=TXManager)
    repository = AsyncMock(spec=UserRepository)
    publisher = AsyncMock(spec=EventPublisher)
    otp_utils = OTPUtils(SimpleNamespace(otp=SimpleNamespace(TTL=300)))
    usecase = ResendOtpUseCase(tx_manager, repository, publisher, otp_utils)
    return usecase, tx_manager, repository, publisher, otp_utils


async def test_resend_otp_reuses_existing_secret():
    usecase, tx_manager, repository, publisher, otp_utils = _make_usecase()
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    secret = otp_utils.generate_otp_secret()
    repository.get_otp_secret.return_value = secret

    result = await usecase(user)

    assert result is True
    repository.set_otp_secret.assert_not_awaited()
    publisher.publish.assert_awaited_once()
    assert publisher.publish.await_args.kwargs["event"] == EventType.OTP_REQUESTED
    tx_manager.commit.assert_awaited_once()


async def test_resend_otp_generates_and_saves_missing_secret():
    usecase, tx_manager, repository, publisher, _ = _make_usecase()
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    repository.get_otp_secret.return_value = None

    result = await usecase(user)

    assert result is True
    repository.set_otp_secret.assert_awaited_once()
    publisher.publish.assert_awaited_once()
    tx_manager.commit.assert_awaited_once()

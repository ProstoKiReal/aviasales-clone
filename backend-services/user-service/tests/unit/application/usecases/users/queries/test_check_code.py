from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.dtos import CheckCodeCommand
from user_service.application.usecases.users.errors import InvalidOtpCodeError
from user_service.application.usecases.users.queries.check_code import (
    CheckCodeUseCase,
)
from user_service.application.utils.otp_utils import OTPUtils
from user_service.domain.users.entities import User


async def test_check_code_returns_token_pair(jwt_utils):
    otp_utils = OTPUtils(SimpleNamespace(otp=SimpleNamespace(TTL=300)))
    secret = otp_utils.generate_otp_secret()
    code = otp_utils.generate_otp_code(secret)
    repository = AsyncMock(spec=UserRepository)
    repository.get_otp_secret.return_value = secret
    usecase = CheckCodeUseCase(repository, jwt_utils, otp_utils)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )

    tokens = await usecase(user, CheckCodeCommand(otp_code=code))

    assert jwt_utils.decode_jwt(tokens.access_token)["token_type"] == "access"
    assert jwt_utils.decode_jwt(tokens.refresh_token)["token_type"] == "refresh"


async def test_check_code_rejects_invalid_otp(jwt_utils):
    otp_utils = OTPUtils(SimpleNamespace(otp=SimpleNamespace(TTL=300)))
    repository = AsyncMock(spec=UserRepository)
    repository.get_otp_secret.return_value = otp_utils.generate_otp_secret()
    usecase = CheckCodeUseCase(repository, jwt_utils, otp_utils)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )

    with pytest.raises(InvalidOtpCodeError):
        await usecase(user, CheckCodeCommand(otp_code="000000"))

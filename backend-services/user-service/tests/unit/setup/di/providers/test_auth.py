import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from user_service.application.errors import TokenDecodeError
from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.usecases.users.errors import (
    AuthenticatedUserNotFoundError,
    InvalidAuthenticationSchemeError,
    InvalidAuthorizationHeaderError,
    InvalidTokenError,
    InvalidTokenPayloadError,
    MissingTokenError,
)
from user_service.application.usecases.users.queries.get_user_by_id import (
    GetUserByIdUseCase,
)
from user_service.domain.users.entities import User
from user_service.setup.di.providers.auth import AuthProvider


def _make_user() -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )


def _make_request(cookies=None, headers=None):
    return SimpleNamespace(
        cookies=cookies or {},
        headers=headers or {},
    )


def _make_provider():
    provider = AuthProvider()
    get_user = AsyncMock(spec=GetUserByIdUseCase)
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    return provider, get_user, blacklist


async def test_authenticate_request_returns_user(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    user = _make_user()
    get_user.return_value = user
    token = jwt_utils.create_access_token({"sub": str(user.id)})
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    result = await provider._authenticate_request(
        request=request,
        get_user_by_id_use_case=get_user,
        token_service=jwt_utils,
        token_blacklist_repository=blacklist,
        allowed_token_types={"access"},
    )

    assert result == user


async def test_authenticate_request_uses_cookie(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    user = _make_user()
    get_user.return_value = user
    token = jwt_utils.create_access_token({"sub": str(user.id)})
    request = _make_request(cookies={"access_token": token})

    result = await provider._authenticate_request(
        request=request,
        get_user_by_id_use_case=get_user,
        token_service=jwt_utils,
        token_blacklist_repository=blacklist,
        allowed_token_types={"access"},
    )

    assert result == user


async def test_authenticate_request_rejects_missing_token(jwt_utils):
    provider, get_user, blacklist = _make_provider()

    with pytest.raises(MissingTokenError):
        await provider._authenticate_request(
            request=_make_request(),
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_malformed_header(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    request = _make_request(headers={"Authorization": "Bearer"})

    with pytest.raises(InvalidAuthorizationHeaderError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_wrong_scheme(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    request = _make_request(headers={"Authorization": "Basic token"})

    with pytest.raises(InvalidAuthenticationSchemeError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_invalid_token(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    request = _make_request(headers={"Authorization": "Bearer invalid"})

    with pytest.raises(InvalidTokenError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_decode_error():
    provider, get_user, blacklist = _make_provider()
    jwt_utils = MagicMock()
    jwt_utils.decode_jwt.side_effect = TokenDecodeError()
    request = _make_request(headers={"Authorization": "Bearer token"})

    with pytest.raises(InvalidTokenError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_blacklisted_token(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    blacklist.contains.return_value = True
    user = _make_user()
    token = jwt_utils.create_access_token({"sub": str(user.id)})
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    with pytest.raises(InvalidTokenError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_wrong_token_type(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    user = _make_user()
    token = jwt_utils.create_access_token(
        {"sub": str(user.id)},
        token_type="otp",
    )
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    with pytest.raises(InvalidTokenError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_invalid_sub(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    token = jwt_utils.create_access_token({"sub": "not-a-uuid"})
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    with pytest.raises(InvalidTokenPayloadError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_authenticate_request_rejects_unknown_user(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    get_user.return_value = None
    token = jwt_utils.create_access_token({"sub": str(uuid.uuid4())})
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    with pytest.raises(AuthenticatedUserNotFoundError):
        await provider._authenticate_request(
            request=request,
            get_user_by_id_use_case=get_user,
            token_service=jwt_utils,
            token_blacklist_repository=blacklist,
            allowed_token_types={"access"},
        )


async def test_get_otp_pending_user_accepts_otp_token(jwt_utils):
    provider, get_user, blacklist = _make_provider()
    user = _make_user()
    get_user.return_value = user
    token = jwt_utils.create_access_token(
        {"sub": str(user.id)},
        token_type="otp",
    )
    request = _make_request(headers={"Authorization": f"Bearer {token}"})

    result = await provider.get_otp_pending_user(
        get_user_by_id_use_case=get_user,
        token_service=jwt_utils,
        token_blacklist_repository=blacklist,
        request=request,
    )

    assert result.user == user

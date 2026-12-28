from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import Response

from user_service.application.usecases.users.dtos import (
    AccessTokenDTO,
    OtpPendingUser,
    TokenPairDTO,
)
from user_service.domain.users.entities import User
from user_service.presentation.http.v1.routers.user_router import (
    check_code,
    get_all_users,
    get_user_by_id,
    login,
    refresh_token,
    register,
    update_profile,
)
from user_service.presentation.http.v1.schemas import (
    OTPCode,
    UserCreate,
    UserLogin,
    UserUpdate,
)


def _make_user() -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )


def _make_config():
    return SimpleNamespace(
        app=SimpleNamespace(is_prod=False),
        auth_jwt=SimpleNamespace(
            ACCESS_TOKEN_EXPIRE_MINUTES=15,
            REFRESH_TOKEN_EXPIRE_DAYS=7,
        ),
    )


async def test_register_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = user

    response = await register(
        UserCreate(
            username=user.username,
            email=user.email,
            password="Password1!",
        ),
        usecase,
    )

    assert response.id == user.id


async def test_check_code_endpoint_sets_cookies():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = TokenPairDTO("access", "refresh")
    response = Response()

    result = await check_code(
        response,
        OTPCode(otp_code="123456"),
        _make_config(),
        usecase,
        OtpPendingUser(user=user),
    )

    assert result == {"message": "Login success"}
    assert response.headers.getlist("set-cookie")


async def test_login_endpoint_sets_cookie():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = AccessTokenDTO("access")
    response = Response()

    result = await login(
        response,
        UserLogin(email=user.email, password="Password1!"),
        usecase,
        _make_config(),
    )

    assert result.access_token == "access"
    assert response.headers.getlist("set-cookie")


async def test_refresh_endpoint_sets_cookies():
    usecase = AsyncMock()
    usecase.return_value = TokenPairDTO("new-access", "new-refresh")
    request = SimpleNamespace(cookies={"refresh_token": "old-refresh"})
    response = Response()

    await refresh_token(
        request,
        response,
        _make_config(),
        usecase,
    )

    assert response.headers.getlist("set-cookie")


async def test_update_profile_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = user

    response = await update_profile(
        UserUpdate(username="new"),
        usecase,
        user,
    )

    assert response.username == user.username


async def test_get_all_users_endpoint_maps_users():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = [user]

    response = await get_all_users(usecase, user)

    assert [item.id for item in response] == [user.id]


async def test_get_user_by_id_endpoint_maps_user():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = user

    response = await get_user_by_id(user.id, usecase, user)

    assert response.id == user.id

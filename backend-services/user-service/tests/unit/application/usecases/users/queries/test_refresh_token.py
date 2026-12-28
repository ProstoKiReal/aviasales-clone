import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.dtos import RefreshTokenCommand
from user_service.application.usecases.users.errors import (
    InvalidTokenError,
    InvalidTokenPayloadError,
    UserNotFoundError,
)
from user_service.application.usecases.users.queries.refresh_token import (
    RefreshTokenUseCase,
)
from user_service.domain.users.entities import User


def _make_user() -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )


async def test_refresh_token_returns_new_pair_and_blacklists_old(jwt_utils):
    user = _make_user()
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = user
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    usecase = RefreshTokenUseCase(repository, jwt_utils, blacklist)
    old_token = jwt_utils.create_refresh_token({"sub": str(user.id)})

    tokens = await usecase(RefreshTokenCommand(refresh_token=old_token))

    assert jwt_utils.decode_jwt(tokens.access_token)["token_type"] == "access"
    assert jwt_utils.decode_jwt(tokens.refresh_token)["token_type"] == "refresh"
    blacklist.add.assert_awaited_once()
    assert blacklist.add.await_args.args[0] == old_token
    assert blacklist.add.await_args.args[1] > 0


async def test_refresh_token_rejects_invalid_token(jwt_utils):
    usecase = RefreshTokenUseCase(
        AsyncMock(spec=UserRepository),
        jwt_utils,
        AsyncMock(spec=TokenBlacklistRepository),
    )

    with pytest.raises(InvalidTokenError):
        await usecase(RefreshTokenCommand(refresh_token="invalid-token"))


async def test_refresh_token_rejects_access_token(jwt_utils):
    user = _make_user()
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    usecase = RefreshTokenUseCase(
        AsyncMock(spec=UserRepository),
        jwt_utils,
        blacklist,
    )
    access_token = jwt_utils.create_access_token({"sub": str(user.id)})

    with pytest.raises(InvalidTokenError):
        await usecase(RefreshTokenCommand(refresh_token=access_token))

    blacklist.contains.assert_not_awaited()


async def test_refresh_token_rejects_blacklisted_token(jwt_utils):
    user = _make_user()
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = user
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = True
    usecase = RefreshTokenUseCase(repository, jwt_utils, blacklist)
    token = jwt_utils.create_refresh_token({"sub": str(user.id)})

    with pytest.raises(InvalidTokenError):
        await usecase(RefreshTokenCommand(refresh_token=token))


async def test_refresh_token_rejects_missing_sub(jwt_utils):
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    usecase = RefreshTokenUseCase(
        AsyncMock(spec=UserRepository),
        jwt_utils,
        blacklist,
    )
    token = jwt_utils.create_refresh_token({})

    with pytest.raises(InvalidTokenPayloadError):
        await usecase(RefreshTokenCommand(refresh_token=token))


async def test_refresh_token_rejects_invalid_sub(jwt_utils):
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    usecase = RefreshTokenUseCase(
        AsyncMock(spec=UserRepository),
        jwt_utils,
        blacklist,
    )
    token = jwt_utils.create_refresh_token({"sub": "not-a-uuid"})

    with pytest.raises(InvalidTokenPayloadError):
        await usecase(RefreshTokenCommand(refresh_token=token))


async def test_refresh_token_rejects_unknown_user(jwt_utils):
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = None
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    usecase = RefreshTokenUseCase(repository, jwt_utils, blacklist)
    token = jwt_utils.create_refresh_token({"sub": str(uuid.uuid4())})

    with pytest.raises(UserNotFoundError):
        await usecase(RefreshTokenCommand(refresh_token=token))


async def test_refresh_token_does_not_blacklist_expired_payload():
    user = _make_user()
    repository = AsyncMock(spec=UserRepository)
    repository.get.return_value = user
    blacklist = AsyncMock(spec=TokenBlacklistRepository)
    blacklist.contains.return_value = False
    jwt_utils = MagicMock()
    jwt_utils.decode_jwt.return_value = {
        "sub": str(user.id),
        "token_type": "refresh",
        "exp": 0,
    }
    jwt_utils.get_remaining_ttl_seconds.return_value = 0
    usecase = RefreshTokenUseCase(repository, jwt_utils, blacklist)

    await usecase(RefreshTokenCommand(refresh_token="token"))

    blacklist.add.assert_not_awaited()
    jwt_utils.create_token_pair.assert_called_once_with(user.id)

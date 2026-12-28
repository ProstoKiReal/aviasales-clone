from unittest.mock import AsyncMock

from user_service.application.ports.cache import TokenBlacklistRepository
from user_service.application.usecases.users.commands.logout import (
    LogoutUseCase,
)
from user_service.application.usecases.users.dtos import LogoutCommand


async def test_logout_blacklists_valid_tokens(jwt_utils):
    repository = AsyncMock(spec=TokenBlacklistRepository)
    access_token = jwt_utils.create_access_token({"sub": "user-1"})
    refresh_token = jwt_utils.create_refresh_token({"sub": "user-1"})
    usecase = LogoutUseCase(jwt_utils, repository)

    await usecase(
        LogoutCommand(
            access_token=access_token,
            refresh_token=refresh_token,
        ),
    )

    assert repository.add.await_count == 2
    first_call, second_call = repository.add.await_args_list
    assert first_call.args[0] == access_token
    assert second_call.args[0] == refresh_token
    assert first_call.args[1] > 0
    assert second_call.args[1] > 0


async def test_logout_ignores_invalid_and_empty_tokens(jwt_utils):
    repository = AsyncMock(spec=TokenBlacklistRepository)
    usecase = LogoutUseCase(jwt_utils, repository)

    await usecase(
        LogoutCommand(
            access_token="invalid-token",
            refresh_token=None,
        ),
    )

    repository.add.assert_not_awaited()

from unittest.mock import AsyncMock, MagicMock

from user_service.application.ports.database.repositories import UserRepository
from user_service.application.usecases.users.queries.verify_token import (
    VerifyTokenUseCase,
)
from user_service.setup.di.providers.usecases import UseCaseProvider


def test_get_verify_token_use_case():
    provider = UseCaseProvider()
    repository = AsyncMock(spec=UserRepository)
    jwt_utils = MagicMock()

    usecase = provider.get_verify_token_use_case(repository, jwt_utils)

    assert isinstance(usecase, VerifyTokenUseCase)
    assert usecase.user_repository is repository
    assert usecase.token_service is jwt_utils

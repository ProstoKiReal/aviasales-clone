from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import (
    ProfileRepository,
    UserRepository,
)
from user_service.application.ports.geocoding import Geocoder
from user_service.application.ports.storage import ObjectStorage
from user_service.application.usecases.profiles.delete_avatar import (
    DeleteAvatarUseCase,
)
from user_service.application.usecases.profiles.get_profile import GetProfileUseCase
from user_service.application.usecases.profiles.search_locations import (
    SearchLocationsUseCase,
)
from user_service.application.usecases.profiles.update_profile import (
    UpdateProfileUseCase,
)
from user_service.application.usecases.profiles.upload_avatar import (
    UploadAvatarUseCase,
)
from user_service.config import Config, S3Config
from user_service.setup.di.providers.usecases import UseCaseProvider


def _make_config():
    return MagicMock(
        spec=Config,
        s3=MagicMock(
            PROFILES_BUCKET="user-profiles",
            PRESIGNED_URL_TTL_SECONDS=900,
        ),
    )


def test_get_profile_use_case_provider():
    provider = UseCaseProvider()
    repository = AsyncMock(spec=ProfileRepository)
    storage = AsyncMock(spec=ObjectStorage)

    usecase = provider.get_get_profile_use_case(repository, storage, _make_config())

    assert isinstance(usecase, GetProfileUseCase)
    assert usecase.profile_repository is repository
    assert usecase.storage is storage
    assert usecase.bucket == "user-profiles"
    assert usecase.presigned_url_ttl_seconds == 900


def test_update_profile_use_case_provider():
    provider = UseCaseProvider()
    tx_manager = AsyncMock(spec=TXManager)
    user_repository = AsyncMock(spec=UserRepository)
    profile_repository = AsyncMock(spec=ProfileRepository)
    storage = AsyncMock(spec=ObjectStorage)
    geocoder = AsyncMock(spec=Geocoder)

    usecase = provider.get_update_profile_use_case(
        tx_manager,
        user_repository,
        profile_repository,
        storage,
        geocoder,
        _make_config(),
    )

    assert isinstance(usecase, UpdateProfileUseCase)
    assert usecase.tx_manager is tx_manager
    assert usecase.user_repository is user_repository
    assert usecase.profile_repository is profile_repository
    assert usecase.storage is storage
    assert usecase.geocoder is geocoder


def test_upload_and_delete_avatar_use_case_providers():
    provider = UseCaseProvider()
    tx_manager = AsyncMock(spec=TXManager)
    profile_repository = AsyncMock(spec=ProfileRepository)
    storage = AsyncMock(spec=ObjectStorage)
    config = _make_config()

    upload_usecase = provider.get_upload_avatar_use_case(
        tx_manager,
        profile_repository,
        storage,
        config,
    )
    delete_usecase = provider.get_delete_avatar_use_case(
        tx_manager,
        profile_repository,
        storage,
        config,
    )

    assert isinstance(upload_usecase, UploadAvatarUseCase)
    assert isinstance(delete_usecase, DeleteAvatarUseCase)
    assert upload_usecase.bucket == "user-profiles"
    assert delete_usecase.presigned_url_ttl_seconds == 900


def test_config_s3_requires_env(monkeypatch):
    for env_name in (
        "S3_ENDPOINT",
        "S3_PUBLIC_ENDPOINT",
        "S3_ACCESS_KEY",
        "S3_SECRET_KEY",
        "S3_REGION",
        "S3_PROFILES_BUCKET",
        "S3_DOCUMENTS_BUCKET",
        "S3_PRESIGNED_URL_TTL_SECONDS",
    ):
        monkeypatch.delenv(env_name, raising=False)

    with pytest.raises(ValidationError):
        S3Config()


def test_search_locations_use_case_provider():
    provider = UseCaseProvider()
    geocoder = AsyncMock(spec=Geocoder)

    usecase = provider.get_search_locations_use_case(geocoder)

    assert isinstance(usecase, SearchLocationsUseCase)
    assert usecase.geocoder is geocoder

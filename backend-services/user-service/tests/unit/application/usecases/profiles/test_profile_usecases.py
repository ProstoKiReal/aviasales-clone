import uuid
from unittest.mock import AsyncMock

import pytest

from user_service.application.errors import ObjectStorageError
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import (
    ProfileRepository,
    UserRepository,
)
from user_service.application.ports.geocoding import Geocoder, GeocodingResult
from user_service.application.ports.storage import ObjectStorage
from user_service.application.usecases.profiles.delete_avatar import (
    DeleteAvatarUseCase,
)
from user_service.application.usecases.profiles.dtos import UpdateProfileCommand
from user_service.application.usecases.profiles.errors import (
    LocationNotFoundError,
)
from user_service.application.usecases.profiles.get_profile import GetProfileUseCase
from user_service.application.usecases.profiles.update_profile import (
    UpdateProfileUseCase,
)
from user_service.application.usecases.profiles.upload_avatar import (
    UploadAvatarUseCase,
)
from user_service.domain.profiles.entities import Profile
from user_service.domain.profiles.errors import (
    AvatarTooLargeError,
    BioTooLongError,
    EmptyAvatarError,
    InvalidAvatarContentError,
    UnsupportedAvatarContentTypeError,
)
from user_service.domain.users.entities import User

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
BUCKET = "user-profiles"
TTL = 600


def _make_user() -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )


def _make_profile(user_id: uuid.UUID, **kwargs) -> Profile:
    return Profile(user_id=user_id, **kwargs)


def _make_geocoder(
    results: list[GeocodingResult] | None = None,
) -> AsyncMock:
    geocoder = AsyncMock(spec=Geocoder)
    geocoder.search.return_value = results or []
    return geocoder


def _moscow_result() -> GeocodingResult:
    return GeocodingResult(
        label="Moscow, Russia",
        name="Moscow",
        region="Moscow",
        country="Russia",
        latitude=55.75,
        longitude=37.61,
    )


def _make_storage() -> AsyncMock:
    storage = AsyncMock(spec=ObjectStorage)
    storage.get_presigned_url.side_effect = lambda *, bucket, key, expires_in: (
        f"https://s3.local/{bucket}/{key}"
    )
    return storage


async def test_get_profile_creates_default_dto_when_profile_missing():
    user = _make_user()
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = None
    storage = _make_storage()
    usecase = GetProfileUseCase(repository, storage, BUCKET, TTL)

    result = await usecase(user)

    assert result.user_id == user.id
    assert result.username == user.username
    assert result.bio == ""
    assert result.location is None
    assert result.avatar_url is None
    storage.get_presigned_url.assert_not_awaited()


async def test_get_profile_builds_presigned_avatar_url():
    user = _make_user()
    profile = _make_profile(
        user.id,
        bio="hello",
        location="Moscow",
        avatar_key="avatars/key.png",
    )
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = profile
    storage = _make_storage()
    usecase = GetProfileUseCase(repository, storage, BUCKET, TTL)

    result = await usecase(user)

    assert result.bio == "hello"
    assert result.location == "Moscow"
    assert result.avatar_url == "https://s3.local/user-profiles/avatars/key.png"
    storage.get_presigned_url.assert_awaited_once_with(
        bucket=BUCKET,
        key="avatars/key.png",
        expires_in=TTL,
    )


async def test_update_profile_updates_username_bio_and_location():
    user = _make_user()
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = None
    repository_profile.create.side_effect = lambda profile: profile
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    repository_user.update.side_effect = lambda _id, updated: updated
    tx_manager = AsyncMock(spec=TXManager)
    storage = _make_storage()
    usecase = UpdateProfileUseCase(
        tx_manager,
        repository_user,
        repository_profile,
        storage,
        BUCKET,
        TTL,
        _make_geocoder([_moscow_result()]),
    )

    result = await usecase(
        user,
        UpdateProfileCommand(
            username="new-name",
            bio="  new bio  ",
            location="  Moscow  ",
        ),
    )

    assert result.username == "new-name"
    assert result.bio == "new bio"
    assert result.location == "Moscow, Russia"
    assert user.username == "new-name"
    repository_profile.create.assert_awaited_once()
    repository_user.update.assert_awaited_once()
    tx_manager.commit.assert_awaited_once()


async def test_update_profile_updates_existing_profile_and_clears_location():
    user = _make_user()
    profile = _make_profile(user.id, bio="old", location="Old city")
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = profile
    repository_profile.update.side_effect = lambda updated: updated
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    tx_manager = AsyncMock(spec=TXManager)
    usecase = UpdateProfileUseCase(
        tx_manager,
        repository_user,
        repository_profile,
        _make_storage(),
        BUCKET,
        TTL,
        _make_geocoder(),
    )

    result = await usecase(user, UpdateProfileCommand(location=""))

    assert result.bio == "old"
    assert result.location is None
    repository_profile.update.assert_awaited_once()
    repository_user.update.assert_not_awaited()
    usecase.geocoder.search.assert_not_awaited()


async def test_update_profile_raises_for_missing_user():
    user = _make_user()
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = None
    usecase = UpdateProfileUseCase(
        AsyncMock(spec=TXManager),
        repository_user,
        AsyncMock(spec=ProfileRepository),
        _make_storage(),
        BUCKET,
        TTL,
        _make_geocoder(),
    )

    from user_service.application.usecases.users.errors import UserNotFoundError

    with pytest.raises(UserNotFoundError):
        await usecase(user, UpdateProfileCommand(bio="new"))


async def test_update_profile_raises_for_too_long_bio():
    user = _make_user()
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = None
    usecase = UpdateProfileUseCase(
        AsyncMock(spec=TXManager),
        repository_user,
        repository_profile,
        _make_storage(),
        BUCKET,
        TTL,
        _make_geocoder(),
    )

    with pytest.raises(BioTooLongError):
        await usecase(user, UpdateProfileCommand(bio="x" * 501))


async def test_update_profile_rejects_nonexistent_location():
    user = _make_user()
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = _make_profile(user.id)
    tx_manager = AsyncMock(spec=TXManager)
    geocoder = _make_geocoder([])
    usecase = UpdateProfileUseCase(
        tx_manager,
        repository_user,
        repository_profile,
        _make_storage(),
        BUCKET,
        TTL,
        geocoder,
    )

    with pytest.raises(LocationNotFoundError):
        await usecase(user, UpdateProfileCommand(location="Nowhere"))

    geocoder.search.assert_awaited_once_with("Nowhere", 5)
    repository_profile.update.assert_not_awaited()
    tx_manager.commit.assert_not_awaited()


async def test_update_profile_validates_location_outside_transaction_and_stores_canonical_label():
    user = _make_user()
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = _make_profile(user.id)
    repository_profile.update.side_effect = lambda updated: updated
    geocoder = _make_geocoder(
        [
            GeocodingResult(
                label="Казань, Татарстан, Россия",
                name="Казань",
                region="Татарстан",
                country="Россия",
                latitude=55.79,
                longitude=49.12,
            ),
        ],
    )
    usecase = UpdateProfileUseCase(
        AsyncMock(spec=TXManager),
        repository_user,
        repository_profile,
        _make_storage(),
        BUCKET,
        TTL,
        geocoder,
    )

    result = await usecase(user, UpdateProfileCommand(location="  казань  "))

    assert result.location == "Казань, Татарстан, Россия"
    geocoder.search.assert_awaited_once_with("казань", 5)


async def test_update_profile_does_not_call_geocoder_without_location():
    user = _make_user()
    repository_user = AsyncMock(spec=UserRepository)
    repository_user.get.return_value = user
    repository_profile = AsyncMock(spec=ProfileRepository)
    repository_profile.get.return_value = _make_profile(user.id)
    repository_profile.update.side_effect = lambda updated: updated
    geocoder = _make_geocoder()
    usecase = UpdateProfileUseCase(
        AsyncMock(spec=TXManager),
        repository_user,
        repository_profile,
        _make_storage(),
        BUCKET,
        TTL,
        geocoder,
    )

    await usecase(user, UpdateProfileCommand(bio="new"))

    geocoder.search.assert_not_awaited()


@pytest.mark.parametrize(
    ("content", "content_type", "error"),
    [
        (b"", "image/png", EmptyAvatarError),
        (PNG, "image/gif", UnsupportedAvatarContentTypeError),
        (b"garbage", "image/png", InvalidAvatarContentError),
    ],
)
async def test_upload_avatar_validates_file(content, content_type, error):
    user = _make_user()
    storage = _make_storage()
    usecase = UploadAvatarUseCase(
        AsyncMock(spec=TXManager),
        AsyncMock(spec=ProfileRepository),
        storage,
        BUCKET,
        TTL,
    )

    with pytest.raises(error):
        await usecase(user, content, content_type)

    storage.upload.assert_not_awaited()


async def test_upload_avatar_rejects_too_large_file():
    user = _make_user()
    storage = _make_storage()
    usecase = UploadAvatarUseCase(
        AsyncMock(spec=TXManager),
        AsyncMock(spec=ProfileRepository),
        storage,
        BUCKET,
        TTL,
        max_avatar_size_bytes=4,
    )

    with pytest.raises(AvatarTooLargeError):
        await usecase(user, PNG, "image/png")


async def test_upload_avatar_uploads_new_object_and_deletes_old_one():
    user = _make_user()
    profile = _make_profile(user.id, avatar_key="avatars/old.png")
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = profile
    repository.update.side_effect = lambda updated: updated
    storage = _make_storage()
    tx_manager = AsyncMock(spec=TXManager)
    usecase = UploadAvatarUseCase(
        tx_manager,
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user, PNG, "image/png")

    assert result.avatar_url is not None
    assert result.avatar_url.startswith("https://s3.local/user-profiles/avatars/")
    assert profile.avatar_key is not None
    assert profile.avatar_key.endswith(".png")
    storage.upload.assert_awaited_once()
    upload_kwargs = storage.upload.await_args.kwargs
    assert upload_kwargs["bucket"] == BUCKET
    assert upload_kwargs["data"] == PNG
    assert upload_kwargs["content_type"] == "image/png"
    assert upload_kwargs["key"] == profile.avatar_key
    storage.delete.assert_awaited_once_with(
        bucket=BUCKET,
        key="avatars/old.png",
    )
    tx_manager.commit.assert_awaited_once()


async def test_upload_avatar_creates_profile_when_missing():
    user = _make_user()
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = None
    repository.create.side_effect = lambda profile: profile
    storage = _make_storage()
    usecase = UploadAvatarUseCase(
        AsyncMock(spec=TXManager),
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user, PNG, "image/png")

    assert result.avatar_url is not None
    repository.create.assert_awaited_once()
    storage.delete.assert_not_awaited()


async def test_upload_avatar_compensates_failed_db_transaction():
    user = _make_user()
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = _make_profile(user.id)
    repository.update.side_effect = RuntimeError("db failed")
    storage = _make_storage()
    usecase = UploadAvatarUseCase(
        AsyncMock(spec=TXManager),
        repository,
        storage,
        BUCKET,
        TTL,
    )

    with pytest.raises(RuntimeError):
        await usecase(user, PNG, "image/png")

    storage.upload.assert_awaited_once()
    new_key = storage.upload.await_args.kwargs["key"]
    storage.delete.assert_awaited_once_with(bucket=BUCKET, key=new_key)


async def test_upload_avatar_ignores_old_object_delete_failure():
    user = _make_user()
    profile = _make_profile(user.id, avatar_key="avatars/old.png")
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = profile
    repository.update.side_effect = lambda updated: updated
    storage = _make_storage()
    storage.delete.side_effect = ObjectStorageError()
    usecase = UploadAvatarUseCase(
        AsyncMock(spec=TXManager),
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user, PNG, "image/png")

    assert result.avatar_url is not None
    storage.delete.assert_awaited_once()


async def test_delete_avatar_removes_key_and_object():
    user = _make_user()
    profile = _make_profile(user.id, avatar_key="avatars/key.png")
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = profile
    repository.update.side_effect = lambda updated: updated
    storage = _make_storage()
    tx_manager = AsyncMock(spec=TXManager)
    usecase = DeleteAvatarUseCase(
        tx_manager,
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user)

    assert result.avatar_url is None
    assert profile.avatar_key is None
    storage.delete.assert_awaited_once_with(
        bucket=BUCKET,
        key="avatars/key.png",
    )
    tx_manager.commit.assert_awaited_once()


async def test_delete_avatar_creates_profile_when_missing():
    user = _make_user()
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = None
    repository.create.side_effect = lambda profile: profile
    storage = _make_storage()
    usecase = DeleteAvatarUseCase(
        AsyncMock(spec=TXManager),
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user)

    assert result.avatar_url is None
    repository.create.assert_awaited_once()
    storage.delete.assert_not_awaited()


async def test_delete_avatar_without_existing_avatar_is_noop():
    user = _make_user()
    profile = _make_profile(user.id)
    repository = AsyncMock(spec=ProfileRepository)
    repository.get.return_value = profile
    storage = _make_storage()
    usecase = DeleteAvatarUseCase(
        AsyncMock(spec=TXManager),
        repository,
        storage,
        BUCKET,
        TTL,
    )

    result = await usecase(user)

    assert result.avatar_url is None
    repository.update.assert_not_awaited()
    storage.delete.assert_not_awaited()

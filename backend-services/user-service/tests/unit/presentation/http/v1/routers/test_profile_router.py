from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from user_service.application.usecases.profiles.dtos import (
    LocationSuggestionDTO,
    ProfileDTO,
)
from user_service.domain.users.entities import User
from user_service.presentation.http.v1.routers.profile_router import (
    delete_avatar,
    get_profile,
    search_locations,
    update_profile,
    upload_avatar,
)
from user_service.presentation.http.v1.schemas import ProfileUpdate


def _make_user() -> User:
    return User(
        username="traveller",
        email="traveller@example.com",
        password_hash="hash",
    )


def _make_dto(user: User) -> ProfileDTO:
    now = datetime.now(UTC)
    return ProfileDTO(
        user_id=user.id,
        username=user.username,
        bio="bio",
        location="Moscow",
        avatar_url="https://s3.local/avatar.png",
        created_at=now,
        updated_at=now,
    )


async def test_get_profile_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = _make_dto(user)

    response = await get_profile(usecase, user)

    assert response.user_id == user.id
    assert response.avatar_url == "https://s3.local/avatar.png"
    usecase.assert_awaited_once_with(user)


async def test_update_profile_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = _make_dto(user)

    response = await update_profile(ProfileUpdate(bio="bio"), usecase, user)

    assert response.bio == "bio"
    usecase.assert_awaited_once()


async def test_upload_avatar_endpoint_reads_file_and_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = _make_dto(user)
    file = SimpleNamespace(
        content_type="image/png",
        read=AsyncMock(return_value=b"png-bytes"),
    )

    response = await upload_avatar(usecase, user, file)

    assert response.avatar_url == "https://s3.local/avatar.png"
    usecase.assert_awaited_once_with(user, b"png-bytes", "image/png")


async def test_upload_avatar_endpoint_limits_read_size():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = _make_dto(user)
    file = SimpleNamespace(
        content_type="image/png",
        read=AsyncMock(return_value=b"png-bytes"),
    )

    await upload_avatar(usecase, user, file)

    file.read.assert_awaited_once_with(5 * 1024 * 1024 + 1)


async def test_delete_avatar_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    dto = _make_dto(user)
    usecase.return_value = dto
    dto_without_avatar = ProfileDTO(
        user_id=user.id,
        username=user.username,
        bio="bio",
        location="Moscow",
        avatar_url=None,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )
    usecase.return_value = dto_without_avatar

    response = await delete_avatar(usecase, user)

    assert response.avatar_url is None
    usecase.assert_awaited_once_with(user)


async def test_search_locations_endpoint_maps_response():
    user = _make_user()
    usecase = AsyncMock()
    usecase.return_value = [
        LocationSuggestionDTO(
            label="Москва, Россия",
            name="Москва",
            region="Москва",
            country="Россия",
            latitude=55.7558,
            longitude=37.6173,
        ),
    ]

    response = await search_locations(usecase, user, "Моск", 5)

    assert len(response) == 1
    assert response[0].label == "Москва, Россия"
    usecase.assert_awaited_once_with("Моск", 5)

import uuid
from datetime import UTC, datetime

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.application.ports.geocoding import GeocodingResult
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.profile import ProfileModel
from user_service.infrastructure.database.models.user import UserModel

PROFILE_URL = "/api/v1/users/me/profile"
SUGGESTIONS_URL = "/api/v1/users/locations/suggestions"
AVATAR_URL = "/api/v1/users/me/avatar"

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 64
MOSCOW = GeocodingResult(
    label="Москва, Россия",
    name="Москва",
    region="Москва",
    country="Россия",
    latitude=55.7558,
    longitude=37.6173,
)


@pytest_asyncio.fixture
async def regular_user(session) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="traveller",
        email="traveller@example.com",
        password_hash="password-hash",
        role=UserRole.USER,
        email_verified=True,
        token=uuid.uuid4(),
        otp_secret=None,
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    await session.commit()
    return user


@pytest.fixture
def auth_headers(jwt_utils, regular_user):
    token = jwt_utils.create_access_token({"sub": str(regular_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def get_profile_model(session):
    async def _get(user_id: uuid.UUID) -> ProfileModel | None:
        result = await session.execute(
            select(ProfileModel)
            .where(ProfileModel.user_id == user_id)
            .execution_options(populate_existing=True),
        )
        return result.scalar_one_or_none()

    return _get


async def test_get_profile_returns_default_profile(
    client,
    regular_user,
    auth_headers,
):
    response = await client.get(PROFILE_URL, headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == str(regular_user.id)
    assert body["username"] == regular_user.username
    assert body["bio"] == ""
    assert body["location"] is None
    assert body["avatar_url"] is None


async def test_get_profile_requires_authentication(client):
    response = await client.get(PROFILE_URL)

    assert response.status_code == 401


async def test_update_profile_persists_fields_and_username(
    client,
    session,
    regular_user,
    auth_headers,
    get_profile_model,
    geocoder,
):
    geocoder.search.return_value = [MOSCOW]
    response = await client.put(
        PROFILE_URL,
        json={
            "username": "  new-name  ",
            "bio": "  Люблю путешествовать  ",
            "location": "  Москва  ",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "new-name"
    assert body["bio"] == "Люблю путешествовать"
    assert body["location"] == "Москва, Россия"

    user_id = regular_user.id
    session.expire_all()
    profile = await get_profile_model(user_id)
    assert profile is not None
    assert profile.bio == "Люблю путешествовать"
    assert profile.location == "Москва, Россия"

    user = await session.get(UserModel, user_id)
    assert user is not None
    assert user.username == "new-name"


async def test_update_profile_clears_location(
    client,
    regular_user,
    auth_headers,
    geocoder,
):
    geocoder.search.return_value = [MOSCOW]
    first = await client.put(
        PROFILE_URL,
        json={"location": "Москва"},
        headers=auth_headers,
    )
    assert first.status_code == 200
    assert first.json()["location"] == "Москва, Россия"

    second = await client.put(
        PROFILE_URL,
        json={"location": ""},
        headers=auth_headers,
    )
    assert second.status_code == 200
    assert second.json()["location"] is None


async def test_update_profile_validates_payload(client, regular_user, auth_headers):
    too_long_bio = await client.put(
        PROFILE_URL,
        json={"bio": "x" * 501},
        headers=auth_headers,
    )
    too_long_location = await client.put(
        PROFILE_URL,
        json={"location": "x" * 101},
        headers=auth_headers,
    )
    empty_username = await client.put(
        PROFILE_URL,
        json={"username": "   "},
        headers=auth_headers,
    )

    assert too_long_bio.status_code == 422
    assert too_long_location.status_code == 422
    assert empty_username.status_code == 422


async def test_update_profile_rejects_nonexistent_location(
    client,
    regular_user,
    auth_headers,
    get_profile_model,
):
    response = await client.put(
        PROFILE_URL,
        json={"location": "Атлантида-несуществующая"},
        headers=auth_headers,
    )

    assert response.status_code == 400
    assert await get_profile_model(regular_user.id) is None


async def test_location_suggestions_return_matching_places(
    client,
    regular_user,
    auth_headers,
    geocoder,
):
    geocoder.search.return_value = [MOSCOW]
    response = await client.get(
        SUGGESTIONS_URL,
        params={"query": "Моск", "limit": 5},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body == [
        {
            "label": "Москва, Россия",
            "name": "Москва",
            "region": "Москва",
            "country": "Россия",
            "latitude": 55.7558,
            "longitude": 37.6173,
        },
    ]
    geocoder.search.assert_awaited_once_with("Моск", 5)


async def test_location_suggestions_validate_query(client, regular_user, auth_headers):
    too_short = await client.get(
        SUGGESTIONS_URL,
        params={"query": "a"},
        headers=auth_headers,
    )
    too_many = await client.get(
        SUGGESTIONS_URL,
        params={"query": "Москва", "limit": 11},
        headers=auth_headers,
    )
    no_results = await client.get(
        SUGGESTIONS_URL,
        params={"query": "Атлантида-несуществующая"},
        headers=auth_headers,
    )

    assert too_short.status_code == 422
    assert too_many.status_code == 422
    assert no_results.status_code == 200
    assert no_results.json() == []


async def test_location_suggestions_require_auth(client):
    response = await client.get(SUGGESTIONS_URL, params={"query": "Моск"})

    assert response.status_code == 401


async def test_update_profile_rejects_blacklisted_token(
    client,
    regular_user,
    jwt_utils,
    blacklist_token,
):
    token = jwt_utils.create_access_token({"sub": str(regular_user.id)})
    await blacklist_token(token)

    response = await client.put(
        PROFILE_URL,
        json={"bio": "blocked"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


async def test_upload_avatar_stores_object_and_returns_accessible_url(
    client,
    regular_user,
    auth_headers,
    get_profile_model,
):
    response = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", PNG, "image/png")},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["avatar_url"] is not None

    profile = await get_profile_model(regular_user.id)
    assert profile is not None
    assert profile.avatar_key is not None
    assert profile.avatar_key.startswith(f"avatars/{regular_user.id}/")
    assert profile.avatar_key.endswith(".png")

    async with httpx.AsyncClient() as http_client:
        image_response = await http_client.get(body["avatar_url"])
    assert image_response.status_code == 200
    assert image_response.content == PNG
    assert image_response.headers["content-type"] == "image/png"


async def test_upload_avatar_replaces_old_object_and_reports_delete(
    client,
    regular_user,
    auth_headers,
):
    first = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.jpeg", JPEG, "image/jpeg")},
        headers=auth_headers,
    )
    assert first.status_code == 200
    old_url = first.json()["avatar_url"]

    second = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.webp", WEBP, "image/webp")},
        headers=auth_headers,
    )
    assert second.status_code == 200
    new_url = second.json()["avatar_url"]
    assert new_url != old_url
    assert new_url is not None

    async with httpx.AsyncClient() as http_client:
        old_response = await http_client.get(old_url)
        new_response = await http_client.get(new_url)
    assert old_response.status_code == 404
    assert new_response.status_code == 200
    assert new_response.content == WEBP


async def test_delete_avatar_removes_object_and_is_idempotent(
    client,
    regular_user,
    auth_headers,
    get_profile_model,
):
    uploaded = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", PNG, "image/png")},
        headers=auth_headers,
    )
    avatar_url = uploaded.json()["avatar_url"]

    deleted = await client.delete(AVATAR_URL, headers=auth_headers)
    assert deleted.status_code == 200
    assert deleted.json()["avatar_url"] is None

    profile = await get_profile_model(regular_user.id)
    assert profile is not None
    assert profile.avatar_key is None

    async with httpx.AsyncClient() as http_client:
        image_response = await http_client.get(avatar_url)
    assert image_response.status_code == 404

    again = await client.delete(AVATAR_URL, headers=auth_headers)
    assert again.status_code == 200
    assert again.json()["avatar_url"] is None


async def test_upload_avatar_rejects_invalid_files(
    client,
    regular_user,
    auth_headers,
):
    empty = await client.post(
        AVATAR_URL,
        files={"file": ("empty.png", b"", "image/png")},
        headers=auth_headers,
    )
    wrong_type = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.txt", b"hello", "text/plain")},
        headers=auth_headers,
    )
    fake_png = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", b"not an image", "image/png")},
        headers=auth_headers,
    )

    assert empty.status_code == 400
    assert wrong_type.status_code == 415
    assert fake_png.status_code == 400


async def test_upload_avatar_rejects_too_large_file(
    client,
    regular_user,
    auth_headers,
):
    too_large = PNG + b"\x00" * (5 * 1024 * 1024)

    response = await client.post(
        AVATAR_URL,
        files={"file": ("big.png", too_large, "image/png")},
        headers=auth_headers,
    )

    assert response.status_code == 413


async def test_avatar_endpoints_require_auth(client):
    upload = await client.post(
        AVATAR_URL,
        files={"file": ("avatar.png", PNG, "image/png")},
    )
    delete = await client.delete(AVATAR_URL)

    assert upload.status_code == 401
    assert delete.status_code == 401

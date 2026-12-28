import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

REFRESH_URL = "/api/v1/users/refresh"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest_asyncio.fixture
async def user(
    session,
    valid_user_payload,
) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username=valid_user_payload["username"],
        email=valid_user_payload["email"],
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
def access_token(jwt_utils, user: UserModel) -> str:
    return jwt_utils.create_access_token({"sub": str(user.id)})


@pytest.fixture
def refresh_token(jwt_utils, user: UserModel) -> str:
    return jwt_utils.create_refresh_token({"sub": str(user.id)})


@pytest.fixture
def expired_refresh_token(jwt_utils, user: UserModel) -> str:
    return jwt_utils.encode_jwt(
        {"sub": str(user.id)},
        expire_timedelta=timedelta(seconds=-1),
    )


async def test_refresh_returns_new_token_pair(
    client,
    user,
    refresh_token,
    jwt_utils,
):
    client.cookies.set("refresh_token", refresh_token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 200

    access_cookie = response.cookies.get("access_token")
    refresh_cookie = response.cookies.get("refresh_token")
    assert access_cookie is not None
    assert refresh_cookie is not None

    assert jwt_utils.decode_jwt(access_cookie)["sub"] == str(user.id)
    assert jwt_utils.decode_jwt(refresh_cookie)["sub"] == str(user.id)


async def test_refresh_rejects_missing_cookie(client):
    response = await client.post(REFRESH_URL)

    assert response.status_code == 401
    assert response.cookies.get("access_token") is None


async def test_refresh_rejects_invalid_token(client):
    client.cookies.set("refresh_token", "invalid-token")

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_expired_token(client, expired_refresh_token):
    client.cookies.set("refresh_token", expired_refresh_token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_token_without_sub(client, jwt_utils):
    token = jwt_utils.create_refresh_token({})
    client.cookies.set("refresh_token", token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_invalid_sub(client, jwt_utils):
    token = jwt_utils.create_refresh_token({"sub": "not-a-uuid"})
    client.cookies.set("refresh_token", token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_unknown_user(client, jwt_utils):
    token = jwt_utils.create_refresh_token({"sub": str(uuid.uuid4())})
    client.cookies.set("refresh_token", token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_blacklisted_token(
    client,
    refresh_token,
    blacklist_token,
):
    await blacklist_token(refresh_token)
    client.cookies.set("refresh_token", refresh_token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_rejects_access_token(client, access_token):
    client.cookies.set("refresh_token", access_token)

    response = await client.post(REFRESH_URL)

    assert response.status_code == 401


async def test_refresh_invalidates_old_refresh_token(
    client,
    refresh_token,
    token_blacklist,
):
    client.cookies.set("refresh_token", refresh_token)

    first_response = await client.post(REFRESH_URL)

    assert first_response.status_code == 200
    assert refresh_token in token_blacklist.tokens
    assert token_blacklist.tokens[refresh_token] > 0

    client.cookies.clear()
    client.cookies.set("refresh_token", refresh_token)
    second_response = await client.post(REFRESH_URL)
    assert second_response.status_code == 401

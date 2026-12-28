import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

ME_URL = "/api/v1/users/me"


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


@pytest_asyncio.fixture
async def other_user(session) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="other",
        email="other@example.com",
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
def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def test_me_returns_current_user(
    client,
    user,
    auth_headers,
):
    response = await client.get(ME_URL, headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "role": UserRole.USER.value,
        "email_verified": True,
    }


async def test_me_accepts_access_token_cookie(
    client,
    user,
    access_token,
):
    client.cookies.set("access_token", access_token)

    response = await client.get(ME_URL)

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)


async def test_me_rejects_missing_token(client):
    response = await client.get(ME_URL)

    assert response.status_code == 401


async def test_me_rejects_invalid_token(client):
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.get(ME_URL, headers=headers)

    assert response.status_code == 401


async def test_me_rejects_invalid_auth_scheme(client, access_token):
    headers = {"Authorization": f"Basic {access_token}"}

    response = await client.get(ME_URL, headers=headers)

    assert response.status_code == 401


async def test_me_rejects_invalid_token_payload(client, jwt_utils):
    token = jwt_utils.create_access_token({"sub": "not-a-uuid"})
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get(ME_URL, headers=headers)

    assert response.status_code == 401


async def test_me_rejects_unknown_user(client, jwt_utils):
    token = jwt_utils.create_access_token({"sub": str(uuid.uuid4())})
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get(ME_URL, headers=headers)

    assert response.status_code == 401


async def test_me_rejects_blacklisted_token(
    client,
    auth_headers,
    access_token,
    blacklist_token,
):
    await blacklist_token(access_token)

    response = await client.get(ME_URL, headers=auth_headers)

    assert response.status_code == 401


async def test_me_ignores_foreign_user_id(
    client,
    user,
    other_user,
    auth_headers,
):
    params = {"user_id": str(other_user.id)}

    response = await client.get(ME_URL, params=params, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["id"] == str(user.id)

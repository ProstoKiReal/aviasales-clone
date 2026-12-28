import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

USERS_URL = "/api/v1/users/"


async def _create_user(
    session,
    *,
    username: str,
    email: str,
    role: UserRole,
) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username=username,
        email=email,
        password_hash="password-hash",
        role=role,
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
async def admin_user(session) -> UserModel:
    return await _create_user(
        session,
        username="admin",
        email="admin@example.com",
        role=UserRole.ADMIN,
    )


@pytest_asyncio.fixture
async def regular_user(session) -> UserModel:
    return await _create_user(
        session,
        username="user",
        email="user@example.com",
        role=UserRole.USER,
    )


@pytest_asyncio.fixture
async def other_user(session) -> UserModel:
    return await _create_user(
        session,
        username="other",
        email="other@example.com",
        role=UserRole.USER,
    )


@pytest.fixture
def make_auth_headers(jwt_utils):
    def _make_auth_headers(user: UserModel) -> dict[str, str]:
        token = jwt_utils.create_access_token({"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    return _make_auth_headers


async def test_get_all_users_returns_users_for_admin(
    client,
    admin_user,
    regular_user,
    other_user,
    make_auth_headers,
):
    headers = make_auth_headers(admin_user)
    expected_users = {
        (str(user.id), user.username, user.email, user.role.value)
        for user in (admin_user, regular_user, other_user)
    }

    response = await client.get(USERS_URL, headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 3
    actual_users = {
        (user["id"], user["username"], user["email"], user["role"])
        for user in body
    }
    assert actual_users == expected_users
    for user in body:
        assert set(user) == {"id", "username", "email", "role", "email_verified"}


async def test_get_all_users_rejects_regular_user(
    client,
    regular_user,
    make_auth_headers,
):
    headers = make_auth_headers(regular_user)

    response = await client.get(USERS_URL, headers=headers)

    assert response.status_code == 403


async def test_get_all_users_rejects_missing_token(client):
    response = await client.get(USERS_URL)

    assert response.status_code == 401


async def test_get_all_users_rejects_invalid_token(client, admin_user):
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.get(USERS_URL, headers=headers)

    assert response.status_code == 401


async def test_get_all_users_rejects_blacklisted_token(
    client,
    admin_user,
    jwt_utils,
    blacklist_token,
):
    token = jwt_utils.create_access_token({"sub": str(admin_user.id)})
    await blacklist_token(token)
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get(USERS_URL, headers=headers)

    assert response.status_code == 401

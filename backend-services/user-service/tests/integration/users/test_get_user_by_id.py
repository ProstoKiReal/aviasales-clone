import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

GET_USER_URL = "/api/v1/users/{user_id}"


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


@pytest.fixture
def make_auth_headers(jwt_utils):
    def _make_auth_headers(user: UserModel) -> dict[str, str]:
        token = jwt_utils.create_access_token({"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    return _make_auth_headers


async def test_get_user_by_id_returns_user_for_admin(
    client,
    admin_user,
    regular_user,
    make_auth_headers,
):
    headers = make_auth_headers(admin_user)
    url = GET_USER_URL.format(user_id=regular_user.id)

    response = await client.get(url, headers=headers)

    assert response.status_code == 200
    assert response.json() == {
        "id": str(regular_user.id),
        "username": regular_user.username,
        "email": regular_user.email,
        "role": UserRole.USER.value,
        "email_verified": True,
    }


async def test_get_user_by_id_rejects_regular_user(
    client,
    regular_user,
    make_auth_headers,
):
    headers = make_auth_headers(regular_user)
    url = GET_USER_URL.format(user_id=regular_user.id)

    response = await client.get(url, headers=headers)

    assert response.status_code == 403


async def test_get_user_by_id_returns_not_found(
    client,
    admin_user,
    make_auth_headers,
):
    headers = make_auth_headers(admin_user)
    url = GET_USER_URL.format(user_id=uuid.uuid4())

    response = await client.get(url, headers=headers)

    assert response.status_code == 404


async def test_get_user_by_id_rejects_invalid_uuid(
    client,
    admin_user,
    make_auth_headers,
):
    headers = make_auth_headers(admin_user)
    url = GET_USER_URL.format(user_id="not-a-uuid")

    response = await client.get(url, headers=headers)

    assert response.status_code == 422


async def test_get_user_by_id_rejects_missing_token(
    client,
    regular_user,
):
    url = GET_USER_URL.format(user_id=regular_user.id)

    response = await client.get(url)

    assert response.status_code == 401


async def test_get_user_by_id_rejects_invalid_token(
    client,
    regular_user,
):
    url = GET_USER_URL.format(user_id=regular_user.id)
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.get(url, headers=headers)

    assert response.status_code == 401


async def test_get_user_by_id_rejects_blacklisted_token(
    client,
    admin_user,
    regular_user,
    jwt_utils,
    blacklist_token,
):
    token = jwt_utils.create_access_token({"sub": str(admin_user.id)})
    await blacklist_token(token)
    headers = {"Authorization": f"Bearer {token}"}
    url = GET_USER_URL.format(user_id=regular_user.id)

    response = await client.get(url, headers=headers)

    assert response.status_code == 401

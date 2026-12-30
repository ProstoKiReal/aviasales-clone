import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel
from user_service.infrastructure.security import BcryptPasswordHasher

UPDATE_ME_URL = "/api/v1/users/me"
OLD_PASSWORD = "OldPassword1!"


@pytest.fixture
def get_user_by_email(session):
    async def _get_user_by_email(email: str) -> UserModel | None:
        result = await session.execute(
            select(UserModel)
            .where(UserModel.email == email)
            .execution_options(populate_existing=True),
        )
        return result.scalar_one_or_none()

    return _get_user_by_email


@pytest_asyncio.fixture
async def admin_user(session) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="admin",
        email="admin@example.com",
        password_hash=BcryptPasswordHasher().hash(OLD_PASSWORD),
        role=UserRole.ADMIN,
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
async def regular_user(session) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="user",
        email="user@example.com",
        password_hash=BcryptPasswordHasher().hash(OLD_PASSWORD),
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
        password_hash=BcryptPasswordHasher().hash(OLD_PASSWORD),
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
def make_auth_headers(jwt_utils):
    def _make_auth_headers(user: UserModel) -> dict[str, str]:
        token = jwt_utils.create_access_token({"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    return _make_auth_headers


@pytest.fixture
def update_payload() -> dict[str, str]:
    return {
        "username": "updatedadmin",
        "email": "updated@example.com",
        "password": "NewPassword1!",
    }


@pytest.fixture
def weak_password_payload() -> dict[str, str]:
    return {"password": "weakpass"}


@pytest.fixture
def invalid_email_payload() -> dict[str, str]:
    return {"email": "not-an-email"}


@pytest.fixture
def duplicate_email_payload(other_user: UserModel) -> dict[str, str]:
    return {"email": other_user.email}


async def test_update_me_updates_all_fields(
    client,
    admin_user,
    make_auth_headers,
    update_payload,
    get_user_by_email,
):
    headers = make_auth_headers(admin_user)

    response = await client.put(
        UPDATE_ME_URL,
        json=update_payload,
        headers=headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(admin_user.id)
    assert body["username"] == update_payload["username"]
    assert body["email"] == update_payload["email"]
    assert body["role"] == UserRole.ADMIN.value

    user = await get_user_by_email(update_payload["email"])
    assert user is not None
    assert user.username == update_payload["username"]
    assert user.email_verified is False
    assert BcryptPasswordHasher().verify(
        update_payload["password"],
        user.password_hash,
    )
    assert not BcryptPasswordHasher().verify(OLD_PASSWORD, user.password_hash)


async def test_update_me_updates_only_username(
    client,
    admin_user,
    make_auth_headers,
    get_user_by_email,
):
    headers = make_auth_headers(admin_user)
    payload = {"username": "newname"}

    response = await client.put(
        UPDATE_ME_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == payload["username"]

    user = await get_user_by_email(admin_user.email)
    assert user is not None
    assert user.username == payload["username"]
    assert user.email == admin_user.email
    assert BcryptPasswordHasher().verify(OLD_PASSWORD, user.password_hash)


async def test_update_me_with_empty_payload_keeps_user_unchanged(
    client,
    admin_user,
    make_auth_headers,
    get_user_by_email,
):
    headers = make_auth_headers(admin_user)

    response = await client.put(
        UPDATE_ME_URL,
        json={},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == admin_user.username
    assert response.json()["email"] == admin_user.email

    user = await get_user_by_email(admin_user.email)
    assert user is not None
    assert user.username == admin_user.username
    assert user.email == admin_user.email


async def test_update_me_allows_regular_user_to_update_own_profile(
    client,
    regular_user,
    make_auth_headers,
    get_user_by_email,
):
    # Arrange
    headers = make_auth_headers(regular_user)
    payload = {
        "username": "updateduser",
        "email": "updated-user@example.com",
        "password": "NewUserPassword1!",
    }

    # Act
    response = await client.put(
        UPDATE_ME_URL,
        json=payload,
        headers=headers,
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["id"] == str(regular_user.id)
    assert response.json()["username"] == payload["username"]
    assert response.json()["email"] == payload["email"]
    assert response.json()["role"] == UserRole.USER.value

    user = await get_user_by_email(payload["email"])
    assert user is not None
    assert user.username == payload["username"]
    assert BcryptPasswordHasher().verify(
        payload["password"],
        user.password_hash,
    )


async def test_update_me_does_not_allow_changing_other_users(
    client,
    regular_user,
    other_user,
    make_auth_headers,
    get_user_by_email,
):
    headers = make_auth_headers(regular_user)
    payload = {
        "username": "regularupdated",
        "id": str(other_user.id),
        "role": UserRole.ADMIN.value,
        "email_verified": False,
    }

    response = await client.put(
        UPDATE_ME_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(regular_user.id)
    assert response.json()["role"] == UserRole.USER.value

    updated_regular_user = await get_user_by_email(regular_user.email)
    assert updated_regular_user is not None
    assert updated_regular_user.username == payload["username"]
    assert updated_regular_user.role == UserRole.USER

    unchanged_other_user = await get_user_by_email(other_user.email)
    assert unchanged_other_user is not None
    assert unchanged_other_user.username == other_user.username
    assert unchanged_other_user.role == UserRole.USER


async def test_update_me_rejects_missing_token(
    client,
    admin_user,
):
    response = await client.put(UPDATE_ME_URL, json={"username": "new"})

    assert response.status_code == 401


async def test_update_me_rejects_invalid_token(client, admin_user):
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.put(
        UPDATE_ME_URL,
        json={"username": "new"},
        headers=headers,
    )

    assert response.status_code == 401


async def test_update_me_rejects_weak_password(
    client,
    admin_user,
    make_auth_headers,
    weak_password_payload,
):
    headers = make_auth_headers(admin_user)

    response = await client.put(
        UPDATE_ME_URL,
        json=weak_password_payload,
        headers=headers,
    )

    assert response.status_code == 400


async def test_update_me_rejects_invalid_email(
    client,
    admin_user,
    make_auth_headers,
    invalid_email_payload,
):
    headers = make_auth_headers(admin_user)

    response = await client.put(
        UPDATE_ME_URL,
        json=invalid_email_payload,
        headers=headers,
    )

    assert response.status_code == 422


async def test_update_me_rejects_duplicate_email(
    client,
    admin_user,
    other_user,
    make_auth_headers,
    duplicate_email_payload,
):
    headers = make_auth_headers(admin_user)

    response = await client.put(
        UPDATE_ME_URL,
        json=duplicate_email_payload,
        headers=headers,
    )

    assert response.status_code == 409


async def test_update_me_rejects_blacklisted_token(
    client,
    admin_user,
    jwt_utils,
    blacklist_token,
    get_user_by_email,
):
    token = jwt_utils.create_access_token({"sub": str(admin_user.id)})
    await blacklist_token(token)
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"username": "blacklisted"}

    response = await client.put(
        UPDATE_ME_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401
    user = await get_user_by_email(admin_user.email)
    assert user is not None
    assert user.username == admin_user.username

import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

LOGOUT_URL = "/api/v1/users/logout"
ME_URL = "/api/v1/users/me"
REFRESH_URL = "/api/v1/users/refresh"


@pytest_asyncio.fixture
async def user(session) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="testuser",
        email="test@example.com",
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


async def test_logout_clears_auth_cookies(client):
    client.cookies.set("access_token", "access-token", domain="test")
    client.cookies.set("refresh_token", "refresh-token", domain="test")

    response = await client.post(LOGOUT_URL)

    assert response.status_code == 200
    assert response.json() == {"message": "Logout success"}

    set_cookie_headers = response.headers.get_list("set-cookie")
    access_headers = [
        header
        for header in set_cookie_headers
        if header.startswith("access_token=")
    ]
    refresh_headers = [
        header
        for header in set_cookie_headers
        if header.startswith("refresh_token=")
    ]
    assert len(access_headers) == 1
    assert len(refresh_headers) == 1
    assert access_headers[0].startswith('access_token=""')
    assert refresh_headers[0].startswith('refresh_token=""')
    assert "max-age=0" in access_headers[0].lower()
    assert "max-age=0" in refresh_headers[0].lower()
    assert "path=/" in access_headers[0].lower()
    assert "path=/" in refresh_headers[0].lower()


async def test_logout_succeeds_without_cookies(client):
    response = await client.post(LOGOUT_URL)

    assert response.status_code == 200
    assert response.json() == {"message": "Logout success"}


async def test_logout_blacklists_tokens(
    client,
    user,
    access_token,
    refresh_token,
    token_blacklist,
):
    client.cookies.set("access_token", access_token)
    client.cookies.set("refresh_token", refresh_token)
    response = await client.post(LOGOUT_URL)

    assert response.status_code == 200
    assert access_token in token_blacklist.tokens
    assert refresh_token in token_blacklist.tokens
    assert token_blacklist.tokens[access_token] > 0
    assert token_blacklist.tokens[refresh_token] > 0


async def test_logout_rejects_blacklisted_access_token(
    client,
    user,
    access_token,
    token_blacklist,
):
    client.cookies.set("access_token", access_token)
    logout_response = await client.post(LOGOUT_URL)
    assert logout_response.status_code == 200

    response = await client.get(
        ME_URL,
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert access_token in token_blacklist.tokens
    assert response.status_code == 401


async def test_logout_rejects_blacklisted_refresh_token(
    client,
    user,
    refresh_token,
    token_blacklist,
):
    client.cookies.set("refresh_token", refresh_token)
    logout_response = await client.post(LOGOUT_URL)
    assert logout_response.status_code == 200
    client.cookies.clear()
    client.cookies.set("refresh_token", refresh_token)

    response = await client.post(REFRESH_URL)

    assert refresh_token in token_blacklist.tokens
    assert response.status_code == 401

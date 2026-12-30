import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio

from user_service.config import config
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel
from user_service.infrastructure.security import PyotpOtpService

CHECK_CODE_URL = "/api/v1/users/check-code"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest.fixture
def otp_secret() -> str:
    return PyotpOtpService(ttl_seconds=config.otp.TTL).generate_secret()


@pytest.fixture
def valid_otp_code(otp_secret: str) -> str:
    return PyotpOtpService(ttl_seconds=config.otp.TTL).generate_code(otp_secret)


@pytest.fixture
def invalid_otp_code(valid_otp_code: str) -> str:
    return "000000" if valid_otp_code != "000000" else "111111"


@pytest_asyncio.fixture
async def user_with_otp(
    session,
    valid_user_payload,
    otp_secret,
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
        otp_secret=otp_secret,
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    await session.commit()
    return user


@pytest.fixture
def access_token(jwt_utils, user_with_otp: UserModel) -> str:
    return jwt_utils.create_access_token({"sub": str(user_with_otp.id)})


@pytest.fixture
def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def test_check_code_success(
    client,
    user_with_otp,
    valid_otp_code,
    auth_headers,
    jwt_utils,
):
    payload = {"otp_code": valid_otp_code}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Login success"}

    access_cookie = response.cookies.get("access_token")
    refresh_cookie = response.cookies.get("refresh_token")
    assert access_cookie is not None
    assert refresh_cookie is not None

    access_payload = jwt_utils.decode_jwt(access_cookie)
    refresh_payload = jwt_utils.decode_jwt(refresh_cookie)
    assert access_payload["sub"] == str(user_with_otp.id)
    assert refresh_payload["sub"] == str(user_with_otp.id)


async def test_check_code_accepts_access_token_cookie(
    client,
    user_with_otp,
    valid_otp_code,
    access_token,
):
    payload = {"otp_code": valid_otp_code}
    client.cookies.set("access_token", access_token)

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
    )

    assert response.status_code == 200
    assert response.cookies.get("access_token") is not None
    assert response.cookies.get("refresh_token") is not None


async def test_check_code_rejects_invalid_otp(
    client,
    user_with_otp,
    invalid_otp_code,
    auth_headers,
):
    payload = {"otp_code": invalid_otp_code}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 403
    assert response.headers.get_list("set-cookie") == []


async def test_check_code_rejects_missing_token(
    client,
    valid_otp_code,
):
    payload = {"otp_code": valid_otp_code}

    response = await client.post(CHECK_CODE_URL, json=payload)

    assert response.status_code == 401


async def test_check_code_rejects_invalid_token(
    client,
    valid_otp_code,
):
    payload = {"otp_code": valid_otp_code}
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401


async def test_check_code_rejects_invalid_auth_scheme(
    client,
    valid_otp_code,
    access_token,
):
    payload = {"otp_code": valid_otp_code}
    headers = {"Authorization": f"Basic {access_token}"}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401


async def test_check_code_rejects_unknown_user(
    client,
    valid_otp_code,
    jwt_utils,
):
    payload = {"otp_code": valid_otp_code}
    unknown_user_token = jwt_utils.create_access_token(
        {"sub": str(uuid.uuid4())},
    )
    headers = {"Authorization": f"Bearer {unknown_user_token}"}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=headers,
    )

    assert response.status_code == 401


async def test_check_code_rejects_blacklisted_token(
    client,
    valid_otp_code,
    auth_headers,
    access_token,
    blacklist_token,
):
    await blacklist_token(access_token)
    payload = {"otp_code": valid_otp_code}

    response = await client.post(
        CHECK_CODE_URL,
        json=payload,
        headers=auth_headers,
    )

    assert response.status_code == 401

import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.application.events import EventType
from user_service.application.utils.jwt_utils import JWTUtils
from user_service.application.utils.otp_utils import OTPUtils
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel
from user_service.setup.config import config

LOGIN_URL = "/api/v1/users/login"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest.fixture
def login_payload(valid_user_payload: dict[str, str]) -> dict[str, str]:
    return {
        "email": valid_user_payload["email"],
        "password": valid_user_payload["password"],
    }


@pytest.fixture
def wrong_password_payload(login_payload: dict[str, str]) -> dict[str, str]:
    return {
        **login_payload,
        "password": "WrongPassword1!",
    }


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
async def user(
    session,
    valid_user_payload,
) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username=valid_user_payload["username"],
        email=valid_user_payload["email"],
        password_hash=JWTUtils.hash_password(valid_user_payload["password"]),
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


async def test_login_success(
    client,
    user,
    login_payload,
    event_publisher,
    get_user_by_email,
    jwt_utils,
):
    response = await client.post(LOGIN_URL, json=login_payload)

    assert response.status_code == 200
    body = response.json()
    access_token = body["access_token"]
    assert access_token
    assert response.cookies.get("access_token") == access_token
    assert response.cookies.get("refresh_token") is None

    token_payload = jwt_utils.decode_jwt(access_token)
    assert token_payload["sub"] == str(user.id)

    updated_user = await get_user_by_email(login_payload["email"])
    assert updated_user is not None
    assert updated_user.otp_secret is not None

    assert len(event_publisher.events) == 1
    event, payload = event_publisher.events[0]
    assert event == EventType.OTP_REQUESTED
    assert payload["user_id"] == str(user.id)
    assert payload["email"] == user.email
    assert OTPUtils(config).verify_otp_code(
        payload["otp_code"],
        updated_user.otp_secret,
    )


async def test_login_rejects_wrong_password(
    client,
    user,
    wrong_password_payload,
    event_publisher,
    get_user_by_email,
):
    response = await client.post(LOGIN_URL, json=wrong_password_payload)

    assert response.status_code == 401
    assert response.cookies.get("access_token") is None
    assert event_publisher.events == []

    unchanged_user = await get_user_by_email(wrong_password_payload["email"])
    assert unchanged_user is not None
    assert unchanged_user.otp_secret is None


async def test_login_rejects_unknown_email(
    client,
    login_payload,
    event_publisher,
):
    payload = {
        **login_payload,
        "email": "unknown@example.com",
    }

    response = await client.post(LOGIN_URL, json=payload)

    assert response.status_code == 401
    assert response.cookies.get("access_token") is None
    assert event_publisher.events == []


async def test_login_rejects_invalid_email_format(
    client,
    login_payload,
    event_publisher,
):
    payload = {
        **login_payload,
        "email": "not-an-email",
    }

    response = await client.post(LOGIN_URL, json=payload)

    assert response.status_code == 422
    assert event_publisher.events == []


async def test_login_rejects_missing_password(
    client,
    login_payload,
    event_publisher,
):
    payload = {"email": login_payload["email"]}

    response = await client.post(LOGIN_URL, json=payload)

    assert response.status_code == 422
    assert event_publisher.events == []


async def test_login_token_cannot_access_protected_routes(
    client,
    user,
    login_payload,
):
    login_response = await client.post(LOGIN_URL, json=login_payload)
    assert login_response.status_code == 200
    login_token = login_response.json()["access_token"]

    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {login_token}"},
    )

    assert response.status_code == 401


async def test_login_token_allows_check_code(
    client,
    user,
    login_payload,
    event_publisher,
):
    login_response = await client.post(LOGIN_URL, json=login_payload)
    assert login_response.status_code == 200
    login_token = login_response.json()["access_token"]
    otp_code = event_publisher.events[-1][1]["otp_code"]

    response = await client.post(
        "/api/v1/users/check-code",
        json={"otp_code": otp_code},
        headers={"Authorization": f"Bearer {login_token}"},
    )

    assert response.status_code == 200
    assert response.cookies.get("access_token") is not None
    assert response.cookies.get("refresh_token") is not None

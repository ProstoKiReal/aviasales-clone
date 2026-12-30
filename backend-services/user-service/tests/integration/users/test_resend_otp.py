import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.application.events import EventType
from user_service.config import config
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel
from user_service.infrastructure.security import PyotpOtpService

RESEND_OTP_URL = "/api/v1/users/resend-otp"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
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
async def user_without_otp(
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
async def user_with_otp(
    user_without_otp,
    session,
) -> UserModel:
    user_without_otp.otp_secret = PyotpOtpService(ttl_seconds=config.otp.TTL).generate_secret()
    await session.commit()
    return user_without_otp


@pytest.fixture
def make_auth_headers(jwt_utils):
    def _make_auth_headers(user: UserModel) -> dict[str, str]:
        token = jwt_utils.create_access_token({"sub": str(user.id)})
        return {"Authorization": f"Bearer {token}"}

    return _make_auth_headers


async def test_resend_otp_uses_existing_secret(
    client,
    user_with_otp,
    make_auth_headers,
    event_publisher,
    get_user_by_email,
):
    headers = make_auth_headers(user_with_otp)
    old_secret = user_with_otp.otp_secret

    response = await client.post(RESEND_OTP_URL, headers=headers)

    assert response.status_code == 200
    assert response.json() is True

    user = await get_user_by_email(user_with_otp.email)
    assert user is not None
    assert user.otp_secret == old_secret

    assert len(event_publisher.events) == 1
    event, payload = event_publisher.events[0]
    assert event == EventType.OTP_REQUESTED
    assert payload["user_id"] == str(user_with_otp.id)
    assert payload["email"] == user_with_otp.email
    assert PyotpOtpService(ttl_seconds=config.otp.TTL).verify_code(
        payload["otp_code"],
        old_secret,
    )


async def test_resend_otp_generates_secret_when_missing(
    client,
    user_without_otp,
    make_auth_headers,
    event_publisher,
    get_user_by_email,
):
    headers = make_auth_headers(user_without_otp)
    assert user_without_otp.otp_secret is None

    response = await client.post(RESEND_OTP_URL, headers=headers)

    assert response.status_code == 200
    assert response.json() is True

    user = await get_user_by_email(user_without_otp.email)
    assert user is not None
    assert user.otp_secret is not None
    assert user.otp_secret != "None"

    assert len(event_publisher.events) == 1
    event, payload = event_publisher.events[0]
    assert event == EventType.OTP_REQUESTED
    assert payload["user_id"] == str(user_without_otp.id)
    assert payload["email"] == user_without_otp.email
    assert PyotpOtpService(ttl_seconds=config.otp.TTL).verify_code(
        payload["otp_code"],
        user.otp_secret,
    )


async def test_resend_otp_rejects_missing_token(
    client,
    user_with_otp,
    event_publisher,
):
    response = await client.post(RESEND_OTP_URL)

    assert response.status_code == 401
    assert event_publisher.events == []


async def test_resend_otp_rejects_invalid_token(
    client,
    user_with_otp,
    event_publisher,
):
    headers = {"Authorization": "Bearer invalid-token"}

    response = await client.post(RESEND_OTP_URL, headers=headers)

    assert response.status_code == 401
    assert event_publisher.events == []


async def test_resend_otp_rejects_unknown_user(
    client,
    jwt_utils,
    event_publisher,
):
    token = jwt_utils.create_access_token({"sub": str(uuid.uuid4())})
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(RESEND_OTP_URL, headers=headers)

    assert response.status_code == 401
    assert event_publisher.events == []


async def test_resend_otp_rejects_blacklisted_token(
    client,
    user_with_otp,
    jwt_utils,
    blacklist_token,
    event_publisher,
):
    token = jwt_utils.create_access_token({"sub": str(user_with_otp.id)})
    await blacklist_token(token)
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(RESEND_OTP_URL, headers=headers)

    assert response.status_code == 401
    assert event_publisher.events == []

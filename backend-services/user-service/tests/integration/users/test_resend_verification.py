import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.application.events import EventType
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

RESEND_VERIFICATION_URL = "/api/v1/users/resend-verification"
VERIFY_EMAIL_URL = "/api/v1/users/verify-email"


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


async def _create_user(session, *, email_verified: bool, issued_at: datetime) -> UserModel:
    now = datetime.now(UTC)
    user = UserModel(
        id=uuid.uuid4(),
        username="testuser",
        email="test@example.com",
        password_hash="password-hash",
        role=UserRole.USER,
        email_verified=email_verified,
        token=uuid.uuid4(),
        token_issued_at=issued_at,
        otp_secret=None,
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    await session.commit()
    return user


@pytest_asyncio.fixture
async def unverified_user(session) -> UserModel:
    return await _create_user(
        session,
        email_verified=False,
        issued_at=datetime.now(UTC),
    )


@pytest_asyncio.fixture
async def verified_user(session) -> UserModel:
    return await _create_user(
        session,
        email_verified=True,
        issued_at=datetime.now(UTC),
    )


@pytest.fixture
def auth_headers(jwt_utils, unverified_user):
    token = jwt_utils.create_access_token({"sub": str(unverified_user.id)})
    return {"Authorization": f"Bearer {token}"}


async def test_resend_verification_rotates_token_and_publishes_event(
    client,
    unverified_user,
    auth_headers,
    event_publisher,
    get_user_by_email,
):
    old_token = unverified_user.token

    response = await client.post(RESEND_VERIFICATION_URL, headers=auth_headers)

    assert response.status_code == 200
    assert response.json() is True

    user = await get_user_by_email(unverified_user.email)
    assert user is not None
    assert user.email_verified is False
    assert user.token != old_token
    assert user.token_issued_at > unverified_user.token_issued_at - timedelta(seconds=1)

    assert len(event_publisher.events) == 1
    event, payload = event_publisher.events[0]
    assert event == EventType.USER_REGISTERED
    assert payload == {
        "user_id": str(user.id),
        "email": user.email,
        "username": user.username,
        "verification_token": str(user.token),
    }


async def test_resend_verification_makes_new_token_usable_for_old_account(
    client,
    session,
    unverified_user,
    auth_headers,
    event_publisher,
    get_user_by_email,
):
    old_issued_at = datetime.now(UTC) - timedelta(days=10)
    unverified_user.created_at = old_issued_at
    unverified_user.token_issued_at = old_issued_at
    await session.commit()

    response = await client.post(RESEND_VERIFICATION_URL, headers=auth_headers)
    assert response.status_code == 200

    _, payload = event_publisher.events[-1]
    verify_response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": payload["verification_token"]},
    )

    assert verify_response.status_code == 200
    user = await get_user_by_email(unverified_user.email)
    assert user is not None
    assert user.email_verified is True


async def test_resend_verification_invalidates_previous_token(
    client,
    unverified_user,
    auth_headers,
    get_user_by_email,
):
    old_token = unverified_user.token

    response = await client.post(RESEND_VERIFICATION_URL, headers=auth_headers)
    assert response.status_code == 200

    verify_response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(old_token)},
    )
    assert verify_response.status_code == 404


async def test_resend_verification_rejects_already_verified_email(
    client,
    verified_user,
    jwt_utils,
    event_publisher,
):
    token = jwt_utils.create_access_token({"sub": str(verified_user.id)})
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(RESEND_VERIFICATION_URL, headers=headers)

    assert response.status_code == 409
    assert event_publisher.events == []


async def test_resend_verification_requires_authentication(client):
    response = await client.post(RESEND_VERIFICATION_URL)
    assert response.status_code == 401


async def test_resend_verification_rejects_get(client, auth_headers):
    response = await client.get(RESEND_VERIFICATION_URL, headers=auth_headers)
    assert response.status_code >= 400

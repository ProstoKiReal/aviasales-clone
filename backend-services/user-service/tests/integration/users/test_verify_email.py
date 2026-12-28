import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.infrastructure.database.models.user import UserModel
from user_service.setup.config import config

REGISTER_URL = "/api/v1/users/register"
VERIFY_EMAIL_URL = "/api/v1/users/verify-email"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest.fixture
def invalid_token() -> uuid.UUID:
    return uuid.uuid4()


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
async def registered_user(
    client,
    event_publisher,
    valid_user_payload,
) -> dict[str, object]:
    response = await client.post(REGISTER_URL, json=valid_user_payload)
    assert response.status_code == 201

    _, payload = event_publisher.events[-1]
    return {
        "email": valid_user_payload["email"],
        "token": uuid.UUID(payload["verification_token"]),
    }


@pytest_asyncio.fixture
async def expired_registered_user(
    registered_user,
    session,
    get_user_by_email,
):
    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    user.token_issued_at = datetime.now(UTC) - timedelta(
        minutes=config.email.TOKEN_TTL_MINUTES + 1,
    )
    await session.commit()
    return registered_user


async def test_verify_email_marks_user_verified(
    client,
    registered_user,
    get_user_by_email,
):
    old_token = registered_user["token"]

    response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(old_token)},
    )

    assert response.status_code == 200
    assert response.json() is True

    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    assert user.email_verified is True
    assert user.token != old_token


async def test_verify_email_rejects_invalid_token(
    client,
    registered_user,
    invalid_token,
    get_user_by_email,
):
    response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(invalid_token)},
    )
    assert response.status_code == 404

    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    assert user.email_verified is False


async def test_verify_email_token_is_single_use(
    client,
    registered_user,
    get_user_by_email,
):
    old_token = registered_user["token"]
    first_response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(old_token)},
    )
    assert first_response.status_code == 200

    second_response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(old_token)},
    )

    assert second_response.status_code == 404

    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    assert user.email_verified is True
    assert user.token != old_token


async def test_verify_email_rejects_expired_token(
    client,
    expired_registered_user,
    get_user_by_email,
):
    old_token = expired_registered_user["token"]

    response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": str(old_token)},
    )

    assert response.status_code == 400

    user = await get_user_by_email(expired_registered_user["email"])
    assert user is not None
    assert user.email_verified is False
    assert user.token == old_token


async def test_verify_email_rejects_invalid_token_format(
    client,
    registered_user,
    get_user_by_email,
):
    invalid_token_value = "not-a-uuid"

    response = await client.post(
        VERIFY_EMAIL_URL,
        json={"token": invalid_token_value},
    )

    assert response.status_code == 422

    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    assert user.email_verified is False


async def test_verify_email_rejects_get_method(
    client,
    registered_user,
    get_user_by_email,
):
    old_token = registered_user["token"]

    response = await client.get(
        VERIFY_EMAIL_URL,
        params={"token": str(old_token)},
    )

    assert response.status_code >= 400
    user = await get_user_by_email(registered_user["email"])
    assert user is not None
    assert user.email_verified is False

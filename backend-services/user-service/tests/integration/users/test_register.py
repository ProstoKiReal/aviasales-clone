import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select

from user_service.application.events import EventType
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel

REGISTER_URL = "/api/v1/users/register"


@pytest.fixture
def valid_user_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest.fixture
def duplicate_user_payload(valid_user_payload: dict[str, str]) -> dict[str, str]:
    return {
        **valid_user_payload,
        "username": "anotheruser",
    }


@pytest.fixture
def weak_password_payload(valid_user_payload: dict[str, str]) -> dict[str, str]:
    return {
        **valid_user_payload,
        "password": "weakpass",
    }


@pytest.fixture
def client_controlled_fields() -> dict[str, object]:
    return {
        "id": str(uuid.uuid4()),
        "role": UserRole.ADMIN.value,
        "email_verified": True,
        "token": str(uuid.uuid4()),
    }


@pytest.fixture
def get_user_by_email(session):
    async def _get_user_by_email(email: str) -> UserModel | None:
        result = await session.execute(
            select(UserModel).where(UserModel.email == email),
        )
        return result.scalar_one_or_none()

    return _get_user_by_email


@pytest_asyncio.fixture
async def registered_user(client, valid_user_payload):
    response = await client.post(REGISTER_URL, json=valid_user_payload)
    assert response.status_code == 201
    return response.json()


async def test_register_creates_user(
    client,
    event_publisher,
    get_user_by_email,
    valid_user_payload,
):
    response = await client.post(REGISTER_URL, json=valid_user_payload)

    assert response.status_code == 201
    body = response.json()
    assert uuid.UUID(body["id"])
    assert body["username"] == valid_user_payload["username"]
    assert body["email"] == valid_user_payload["email"]
    assert body["role"] == UserRole.USER.value
    assert "password" not in body
    assert "password_hash" not in body
    assert "token" not in body

    user = await get_user_by_email(valid_user_payload["email"])
    assert user is not None
    assert str(user.id) == body["id"]
    assert user.username == valid_user_payload["username"]
    assert user.password_hash != valid_user_payload["password"]
    assert user.password_hash.startswith("$2")
    assert user.role == UserRole.USER
    assert user.email_verified is False

    assert len(event_publisher.events) == 1
    event, payload = event_publisher.events[0]
    assert event == EventType.USER_REGISTERED
    assert payload == {
        "user_id": body["id"],
        "email": valid_user_payload["email"],
        "username": valid_user_payload["username"],
        "verification_token": str(user.token),
    }


async def test_register_rejects_duplicate_email(
    client,
    event_publisher,
    get_user_by_email,
    registered_user,
    duplicate_user_payload,
):
    response = await client.post(REGISTER_URL, json=duplicate_user_payload)

    assert response.status_code == 409
    user = await get_user_by_email(duplicate_user_payload["email"])
    assert user is not None
    assert len(event_publisher.events) == 1


async def test_register_rejects_weak_password(
    client,
    event_publisher,
    get_user_by_email,
    weak_password_payload,
):
    response = await client.post(REGISTER_URL, json=weak_password_payload)

    assert response.status_code == 400
    user = await get_user_by_email(weak_password_payload["email"])
    assert user is None
    assert event_publisher.events == []


async def test_register_ignores_client_controlled_fields(
    client,
    get_user_by_email,
    valid_user_payload,
    client_controlled_fields,
):
    payload = {**valid_user_payload, **client_controlled_fields}

    response = await client.post(REGISTER_URL, json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] != client_controlled_fields["id"]
    assert body["role"] == UserRole.USER.value

    user = await get_user_by_email(valid_user_payload["email"])
    assert user is not None
    assert str(user.id) != client_controlled_fields["id"]
    assert str(user.token) != client_controlled_fields["token"]
    assert user.role == UserRole.USER
    assert user.email_verified is False

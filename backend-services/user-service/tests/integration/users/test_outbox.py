import json

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from ..providers import (
    DatabaseTestProvider,
    InMemoryTokenBlacklistRepository,
    TokenBlacklistTestProvider,
)
from user_service.application.events import EventType
from user_service.infrastructure.database.models.outbox import outbox_table
from user_service.infrastructure.database.models.user import UserModel
from user_service.run import make_app

REGISTER_URL = "/api/v1/users/register"


@pytest_asyncio.fixture
async def outbox_client(session_factory, token_blacklist):
    app = make_app(
        DatabaseTestProvider(session_factory),
        TokenBlacklistTestProvider(token_blacklist),
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as http_client:
        yield http_client


@pytest.fixture
def register_payload() -> dict[str, str]:
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Password1!",
    }


@pytest_asyncio.fixture
async def registered_user(
    outbox_client,
    register_payload,
):
    return await outbox_client.post(REGISTER_URL, json=register_payload)


async def test_register_writes_outbox_message(
    outbox_client,
    session,
    register_payload,
):
    response = await outbox_client.post(
        REGISTER_URL,
        json=register_payload,
    )

    assert response.status_code == 201

    rows = (await session.execute(select(outbox_table))).mappings().all()
    assert len(rows) == 1
    outbox_message = rows[0]
    assert outbox_message["queue"] == EventType.USER_REGISTERED.value

    body = json.loads(outbox_message["payload"])
    assert body == {
        "user_id": response.json()["id"],
        "email": register_payload["email"],
        "username": register_payload["username"],
        "verification_token": body["verification_token"],
    }


async def test_register_rolls_back_domain_and_outbox_on_failure(
    outbox_client,
    session,
    register_payload,
    registered_user,
):
    duplicate_response = await outbox_client.post(
        REGISTER_URL,
        json=register_payload,
    )

    assert registered_user.status_code == 201
    assert duplicate_response.status_code == 409

    users = (await session.execute(select(UserModel))).scalars().all()
    assert len(users) == 1

    outbox_rows = (await session.execute(select(outbox_table))).mappings().all()
    assert len(outbox_rows) == 1

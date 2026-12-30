import uuid
from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient

from tests.e2e.helpers import (
    USERS_URL,
    login_and_confirm_otp,
    register_verify_and_login,
    user_payload,
)
from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.user import UserModel
from user_service.infrastructure.security import BcryptPasswordHasher

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "AdminPass123!"


async def test_admin_can_manage_users_while_regular_user_gets_forbidden(
    client,
    app,
    session,
    event_publisher,
):
    regular_payload = user_payload(
        username="regular",
        email="regular@example.com",
    )
    regular_user = await register_verify_and_login(
        client,
        event_publisher,
        regular_payload,
    )
    regular_id = str(regular_user["id"])

    # There is no public API for creating an admin, so seed one directly.
    now = datetime.now(UTC)
    admin = UserModel(
        id=uuid.uuid4(),
        username="admin",
        email=ADMIN_EMAIL,
        password_hash=BcryptPasswordHasher().hash(ADMIN_PASSWORD),
        role=UserRole.ADMIN,
        email_verified=True,
        token=uuid.uuid4(),
        otp_secret=None,
        created_at=now,
        updated_at=now,
    )
    session.add(admin)
    await session.commit()

    # A regular user is forbidden from the admin endpoints.
    forbidden_list = await client.get(USERS_URL)
    assert forbidden_list.status_code == 403

    forbidden_card = await client.get(f"{USERS_URL}{admin.id}")
    assert forbidden_card.status_code == 403

    # An admin logs in through the same OTP flow and gets access.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as admin_client:
        await login_and_confirm_otp(
            admin_client,
            event_publisher,
            ADMIN_EMAIL,
            ADMIN_PASSWORD,
        )

        users_response = await admin_client.get(USERS_URL)
        assert users_response.status_code == 200
        users = users_response.json()
        assert {user["id"] for user in users} == {str(admin.id), regular_id}
        assert all(
            set(user) == {"id", "username", "email", "role", "email_verified"} for user in users
        )

        card_response = await admin_client.get(f"{USERS_URL}{regular_id}")
        assert card_response.status_code == 200
        assert card_response.json() == {
            "id": regular_id,
            "username": regular_payload["username"],
            "email": regular_payload["email"],
            "role": "user",
            "email_verified": True,
        }

import uuid
from datetime import UTC

from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


def test_user_defaults():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )

    assert isinstance(user.id, uuid.UUID)
    assert isinstance(user.token, uuid.UUID)
    assert user.role == UserRole.USER
    assert user.email_verified is False
    assert user.otp_secret is None
    assert user.created_at.tzinfo == UTC
    assert user.updated_at.tzinfo == UTC

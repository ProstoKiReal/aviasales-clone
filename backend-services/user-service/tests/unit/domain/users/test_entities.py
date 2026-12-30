import uuid
from datetime import UTC, datetime, timedelta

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


def test_change_email_requires_verification_and_rotates_token():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="old@example.com",
        password_hash="hash",
        email_verified=True,
    )
    old_token = user.token

    user.change_email("new@example.com", now)

    assert user.email == "new@example.com"
    assert user.email_verified is False
    assert user.token != old_token
    assert user.token_issued_at == now


def test_verify_email_marks_verified_and_rotates_token():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )
    old_token = user.token

    user.verify_email(now)

    assert user.email_verified is True
    assert user.token != old_token
    assert user.updated_at == now


def test_email_verification_token_expiration_is_domain_behavior():
    now = datetime.now(UTC)
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        token_issued_at=now - timedelta(minutes=61),
    )

    assert user.is_email_verification_token_expired(60, now) is True

import uuid

import pytest
from pydantic import ValidationError

from user_service.presentation.http.v1.schemas import (
    TokenBlacklistCheck,
    UserCreate,
    UserUpdate,
    VerifyEmailRequest,
)


def test_user_create_rejects_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(
            username="testuser",
            email="not-an-email",
            password="Password1!",
        )


def test_user_update_allows_none_email():
    schema = UserUpdate(email=None)
    assert schema.email is None


def test_user_update_rejects_invalid_email():
    with pytest.raises(ValidationError):
        UserUpdate(email="not-an-email")


def test_verify_email_request_parses_uuid():
    token = uuid.uuid4()
    schema = VerifyEmailRequest(token=token)
    assert schema.token == token


def test_verify_email_request_rejects_invalid_uuid():
    with pytest.raises(ValidationError):
        VerifyEmailRequest(token="not-a-uuid")


def test_blacklist_check_schema():
    schema = TokenBlacklistCheck(token="token")
    assert schema.token == "token"

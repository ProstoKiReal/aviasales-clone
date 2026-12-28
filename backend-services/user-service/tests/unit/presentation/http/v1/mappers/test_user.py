import uuid
from types import SimpleNamespace

from user_service.application.usecases.users.dtos import AccessTokenDTO
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole
from user_service.presentation.http.v1.mappers import (
    to_access_token_response,
    to_check_code_command,
    to_login_command,
    to_logout_command,
    to_register_command,
    to_refresh_token_command,
    to_update_user_command,
    to_user_response,
    to_user_responses,
)
from user_service.presentation.http.v1.schemas import (
    OTPCode,
    UserCreate,
    UserLogin,
    UserUpdate,
)


def test_to_register_command():
    schema = UserCreate(
        username="testuser",
        email="test@example.com",
        password="Password1!",
    )

    command = to_register_command(schema)

    assert command.username == "testuser"
    assert command.email == "test@example.com"
    assert command.password == "Password1!"


def test_to_login_command():
    schema = UserLogin(
        email="test@example.com",
        password="Password1!",
    )

    command = to_login_command(schema)

    assert command.email == schema.email
    assert command.password == schema.password


def test_to_check_code_command():
    command = to_check_code_command(OTPCode(otp_code="123456"))

    assert command.otp_code == "123456"


def test_to_update_user_command_uses_only_set_fields():
    schema = UserUpdate(username="new-name")

    command = to_update_user_command(schema)

    assert command.username == "new-name"
    assert command.email is None
    assert command.password is None


def test_to_refresh_token_command_defaults_to_empty_string():
    assert to_refresh_token_command(None).refresh_token == ""


def test_to_access_token_response():
    response = to_access_token_response(AccessTokenDTO(access_token="token"))
    assert response.access_token == "token"


def test_to_user_response_and_list():
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        role=UserRole.ADMIN,
    )

    response = to_user_response(user)
    responses = to_user_responses([user])

    assert response.id == user.id
    assert response.role == UserRole.ADMIN
    assert responses == [response]


def test_to_logout_command_maps_tokens_from_request():
    request = SimpleNamespace(
        cookies={"refresh_token": "refresh-token"},
        headers={"Authorization": "Bearer access-token"},
    )

    command = to_logout_command(request)

    assert command.access_token == "access-token"
    assert command.refresh_token == "refresh-token"

from fastapi import Request

from user_service.application.usecases.users.dtos import (
    AccessTokenDTO,
    CheckCodeCommand,
    LoginUserCommand,
    LogoutCommand,
    RefreshTokenCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from user_service.domain.users.entities import User
from user_service.presentation.http.v1.helpers.cookie import (
    get_access_token,
    get_refresh_token,
)
from user_service.presentation.http.v1.schemas import (
    AccessToken,
    OTPCode,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)


def to_register_command(user_data: UserCreate) -> RegisterUserCommand:
    return RegisterUserCommand(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password,
    )


def to_login_command(user_data: UserLogin) -> LoginUserCommand:
    return LoginUserCommand(
        email=user_data.email,
        password=user_data.password,
    )


def to_check_code_command(code: OTPCode) -> CheckCodeCommand:
    return CheckCodeCommand(otp_code=code.otp_code)


def to_update_user_command(user_data: UserUpdate) -> UpdateUserCommand:
    update_data = user_data.model_dump(exclude_unset=True)
    return UpdateUserCommand(
        username=update_data.get("username"),
        email=update_data.get("email"),
        password=update_data.get("password"),
    )


def to_refresh_token_command(
    refresh_token: str | None,
) -> RefreshTokenCommand:
    return RefreshTokenCommand(refresh_token=refresh_token or "")


def to_access_token_response(access_token: AccessTokenDTO) -> AccessToken:
    return AccessToken(access_token=access_token.access_token)


def to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role,
        email_verified=user.email_verified,
    )


def to_user_responses(users: list[User]) -> list[UserResponse]:
    return [to_user_response(user) for user in users]


def to_logout_command(request: Request) -> LogoutCommand:
    return LogoutCommand(
        access_token=get_access_token(request),
        refresh_token=get_refresh_token(request),
    )

import uuid

from dishka.integrations.fastapi import FromDishka
from fastapi import Request, Response, status
from fastapi_error_map import ErrorAwareRouter

from user_service.application.ports.security import TokenService
from user_service.application.usecases.users.commands.login import LoginUseCase
from user_service.application.usecases.users.commands.logout import LogoutUseCase
from user_service.application.usecases.users.commands.register import RegisterUseCase
from user_service.application.usecases.users.commands.resend_otp import (
    ResendOtpUseCase,
)
from user_service.application.usecases.users.commands.resend_verification_email import (
    ResendVerificationEmailUseCase,
)
from user_service.application.usecases.users.commands.update_user import (
    UpdateUserUseCase,
)
from user_service.application.usecases.users.commands.verify_email import (
    VerifyEmailUseCase,
)
from user_service.application.usecases.users.dtos import OtpPendingUser
from user_service.application.usecases.users.queries.check_code import (
    CheckCodeUseCase,
)
from user_service.application.usecases.users.queries.check_token_blacklist import (
    CheckTokenBlacklistUseCase,
)
from user_service.application.usecases.users.queries.get_all_users import (
    GetAllUsersUseCase,
)
from user_service.application.usecases.users.queries.get_me import GetMeUseCase
from user_service.application.usecases.users.queries.get_user import GetUserUseCase
from user_service.application.usecases.users.queries.refresh_token import (
    RefreshTokenUseCase,
)
from user_service.config import Config
from user_service.domain.users.entities import User
from user_service.presentation.http.routing import ErrorAwareDishkaRoute
from user_service.presentation.http.v1.errors import (
    CHECK_CODE_ERROR_MAP,
    GET_ALL_USERS_ERROR_MAP,
    GET_USER_ERROR_MAP,
    LOGIN_ERROR_MAP,
    PROFILE_ERROR_MAP,
    REFRESH_TOKEN_ERROR_MAP,
    REGISTER_ERROR_MAP,
    RESEND_OTP_ERROR_MAP,
    RESEND_VERIFICATION_ERROR_MAP,
    UPDATE_USER_ERROR_MAP,
    VERIFY_EMAIL_ERROR_MAP,
)
from user_service.presentation.http.v1.helpers import (
    ACCESS_TOKEN_COOKIE_MAX_AGE,
    delete_cookies,
    set_cookie,
    set_token_cookies,
)
from user_service.presentation.http.v1.mappers import (
    to_access_token_response,
    to_check_code_command,
    to_login_command,
    to_logout_command,
    to_refresh_token_command,
    to_register_command,
    to_update_user_command,
    to_user_response,
    to_user_responses,
)
from user_service.presentation.http.v1.schemas import (
    AccessToken,
    OTPCode,
    TokenBlacklistCheck,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
    VerifyEmailRequest,
)

router = ErrorAwareRouter(
    prefix="/users",
    tags=["Users"],
    route_class=ErrorAwareDishkaRoute,
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    error_map=REGISTER_ERROR_MAP,
)
async def register(
    user_data: UserCreate,
    usecase: FromDishka[RegisterUseCase],
) -> UserResponse:
    command = to_register_command(user_data)
    user = await usecase(command)
    return to_user_response(user)


@router.post(
    "/verify-email",
    status_code=status.HTTP_200_OK,
    error_map=VERIFY_EMAIL_ERROR_MAP,
)
async def verify_email(
    payload: VerifyEmailRequest,
    usecase: FromDishka[VerifyEmailUseCase],
) -> bool:
    return await usecase(payload.token)


@router.post(
    "/check-code",
    status_code=status.HTTP_200_OK,
    error_map=CHECK_CODE_ERROR_MAP,
)
async def check_code(
    response: Response,
    code: OTPCode,
    config: FromDishka[Config],
    usecase: FromDishka[CheckCodeUseCase],
    current_user: FromDishka[OtpPendingUser],
) -> dict[str, str]:
    command = to_check_code_command(code)
    tokens = await usecase(current_user.user, command)
    set_token_cookies(
        response,
        tokens.access_token,
        tokens.refresh_token,
        config,
    )
    return {"message": "Login success"}


@router.post(
    "/resend-otp",
    status_code=status.HTTP_200_OK,
    error_map=RESEND_OTP_ERROR_MAP,
)
async def resend_otp(
    usecase: FromDishka[ResendOtpUseCase],
    current_user: FromDishka[OtpPendingUser],
) -> bool:
    return await usecase(current_user.user)


@router.post(
    "/resend-verification",
    status_code=status.HTTP_200_OK,
    error_map=RESEND_VERIFICATION_ERROR_MAP,
)
async def resend_verification_email(
    usecase: FromDishka[ResendVerificationEmailUseCase],
    current_user: FromDishka[User],
) -> bool:
    return await usecase(current_user)


@router.post(
    "/login",
    response_model=AccessToken,
    status_code=status.HTTP_200_OK,
    error_map=LOGIN_ERROR_MAP,
)
async def login(
    response: Response,
    user_data: UserLogin,
    usecase: FromDishka[LoginUseCase],
    config: FromDishka[Config],
) -> AccessToken:
    command = to_login_command(user_data)
    access_token = await usecase(command)
    set_cookie(
        response,
        "access_token",
        access_token.access_token,
        ACCESS_TOKEN_COOKIE_MAX_AGE,
        config.app.is_prod,
    )
    return to_access_token_response(access_token)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    error_map=PROFILE_ERROR_MAP,
)
async def get_profile(
    usecase: FromDishka[GetMeUseCase],
    current_user: FromDishka[User],
) -> UserResponse:
    user = await usecase(current_user.id, current_user)
    return to_user_response(user)


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    error_map=REFRESH_TOKEN_ERROR_MAP,
)
async def refresh_token(
    request: Request,
    response: Response,
    config: FromDishka[Config],
    usecase: FromDishka[RefreshTokenUseCase],
) -> None:
    command = to_refresh_token_command(request.cookies.get("refresh_token"))
    new_tokens = await usecase(command)
    set_token_cookies(
        response,
        new_tokens.access_token,
        new_tokens.refresh_token,
        config,
    )


@router.put(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    error_map=UPDATE_USER_ERROR_MAP,
)
async def update_profile(
    user_data: UserUpdate,
    usecase: FromDishka[UpdateUserUseCase],
    current_user: FromDishka[User],
) -> UserResponse:
    command = to_update_user_command(user_data)
    updated_user = await usecase(
        current_user.id,
        command,
        current_user,
    )
    return to_user_response(updated_user)


@router.get(
    "/",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    error_map=GET_ALL_USERS_ERROR_MAP,
)
async def get_all_users(
    usecase: FromDishka[GetAllUsersUseCase],
    current_user: FromDishka[User],
) -> list[UserResponse]:
    users = await usecase(current_user)
    return to_user_responses(users)


@router.get("/.well-known/jwks.json", status_code=status.HTTP_200_OK)
async def get_jwks(
    token_service: FromDishka[TokenService],
) -> dict[str, object]:
    return token_service.get_jwks()


@router.post(
    "/internal/blacklist-check",
    status_code=status.HTTP_200_OK,
)
async def internal_blacklist_check(
    payload: TokenBlacklistCheck,
    usecase: FromDishka[CheckTokenBlacklistUseCase],
) -> dict[str, bool]:
    return {"blacklisted": await usecase(payload.token)}


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    error_map=GET_USER_ERROR_MAP,
)
async def get_user_by_id(
    user_id: uuid.UUID,
    usecase: FromDishka[GetUserUseCase],
    current_user: FromDishka[User],
) -> UserResponse:
    found_user = await usecase(user_id, current_user)
    return to_user_response(found_user)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    response: Response,
    usecase: FromDishka[LogoutUseCase],
) -> dict[str, str]:
    command = to_logout_command(request)
    await usecase(command)
    delete_cookies(response)
    return {"message": "Logout success"}

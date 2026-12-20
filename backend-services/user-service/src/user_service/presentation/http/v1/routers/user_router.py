from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, HTTPException, Request, status, Response

from user_service.presentation.http.v1.schemas.user import (
    OTPCode,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
    AccessToken,
)
from user_service.application.usecases import (
    CheckCodeUseCase,
    GetAllUsersUseCase,
    GetUserUseCase,
    LoginUseCase,
    RefreshTokenUseCase,
    RegisterUseCase,
    ResendOtpUseCase,
    UpdateUserUseCase,
    VerifyEmailUseCase,
)
from user_service.setup.config import Config

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    route_class=DishkaRoute,
)


DAY = 24 * 60 * 60


def _set_cookie(
    response: Response,
    key: str,
    value: str,
    max_age: int,
    secure: bool,
) -> None:
    response.set_cookie(
        key=key,
        value=value,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=max_age,
        path="/",
    )


def _set_token_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    config: Config,
) -> None:
    secure = config.app.MODE == "prod"
    _set_cookie(
        response,
        "access_token",
        access_token,
        config.auth_jwt.ACCESS_TOKEN_EXPIRE_MINUTES,
        secure,
    )
    _set_cookie(
        response,
        "refresh_token",
        refresh_token,
        config.auth_jwt.REFRESH_TOKEN_EXPIRE_DAYS * DAY,
        secure,
    )


def _delete_cookies(response: Response) -> None:
    for key in ("access_token", "refresh_token"):
        response.delete_cookie(
            key=key,
            path="/",
            domain=None,
        )


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    usecase: FromDishka[RegisterUseCase],
):
    try:
        return await usecase(user_data)
    except ValueError as e:
        print(e)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{e}",
        )


@router.get("/verify-email")
async def verify_email(
    token: str,
    usecase: FromDishka[VerifyEmailUseCase],
):
    try:
        return await usecase(token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.post("/check-code")
async def check_code(
    response: Response,
    code: OTPCode,
    config: FromDishka[Config],
    usecase: FromDishka[CheckCodeUseCase],
    current_user: FromDishka[UserResponse],
):
    try:
        tokens = await usecase(current_user, code)
        _set_token_cookies(
            response,
            tokens.access_token,
            tokens.refresh_token,
            config,
        )
        return {"message": "Login success"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )


@router.post("/resend-otp")
async def resend_otp(
    usecase: FromDishka[ResendOtpUseCase],
    current_user: FromDishka[UserResponse],
):
    try:
        return await usecase(current_user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login", response_model=AccessToken)
async def login(
    response: Response,
    user_data: UserLogin,
    usecase: FromDishka[LoginUseCase],
    config: FromDishka[Config],
):
    try:
        access_token = await usecase(user_data)
        _set_cookie(
            response,
            "access_token",
            access_token.access_token,
            5 * 60,
            config.app.MODE == "prod",
        )
        return access_token
    except ValueError as e:
        print(e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"{e}",
        )


@router.get("/me", response_model=UserResponse)
async def get_profile(
    current_user: FromDishka[UserResponse],
):
    return current_user


@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    config: FromDishka[Config],
    usecase: FromDishka[RefreshTokenUseCase],
):
    try:
        refresh_token = request.cookies.get("refresh_token")
        new_tokens = await usecase(refresh_token)
        _set_token_cookies(
            response,
            new_tokens.access_token,
            new_tokens.refresh_token,
            config,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.put("/me", response_model=UserResponse)
async def update_profile(
    user_data: UserUpdate,
    usecase: FromDishka[UpdateUserUseCase],
    current_user: FromDishka[UserResponse],
):
    try:
        return await usecase(
            current_user.id,
            user_data,
            current_user,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.get("/", response_model=list[UserResponse])
async def get_all_users(
    usecase: FromDishka[GetAllUsersUseCase],
    current_user: FromDishka[UserResponse],
):
    try:
        return await usecase(current_user)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{e}",
        )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    usecase: FromDishka[GetUserUseCase],
    current_user: FromDishka[UserResponse],
):
    try:
        return await usecase(user_id, current_user)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{e}",
        )


@router.post("/logout")
async def logout(
    response: Response,
):
    _delete_cookies(response)
    return {"message": "Logout success"}

from fastapi import Response

from user_service.setup.config import Config

DAY = 24 * 60 * 60
ACCESS_TOKEN_COOKIE_MAX_AGE = 5 * 60


def set_cookie(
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


def set_token_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    config: Config,
) -> None:
    secure = config.app.is_prod
    set_cookie(
        response,
        "access_token",
        access_token,
        config.auth_jwt.ACCESS_TOKEN_EXPIRE_MINUTES,
        secure,
    )
    set_cookie(
        response,
        "refresh_token",
        refresh_token,
        config.auth_jwt.REFRESH_TOKEN_EXPIRE_DAYS * DAY,
        secure,
    )


def delete_cookies(response: Response) -> None:
    for key in ("access_token", "refresh_token"):
        response.delete_cookie(
            key=key,
            path="/",
            domain=None,
        )

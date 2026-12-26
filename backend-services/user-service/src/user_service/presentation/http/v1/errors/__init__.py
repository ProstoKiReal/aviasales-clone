from user_service.presentation.http.v1.errors.user import InvalidEmailError
from user_service.presentation.http.v1.errors.user_map import (
    ADMIN_ERROR_MAP,
    AUTH_ERROR_MAP,
    CHECK_CODE_ERROR_MAP,
    GET_ALL_USERS_ERROR_MAP,
    GET_USER_ERROR_MAP,
    LOGIN_ERROR_MAP,
    PROFILE_ERROR_MAP,
    REFRESH_TOKEN_ERROR_MAP,
    REGISTER_ERROR_MAP,
    RESEND_OTP_ERROR_MAP,
    UPDATE_USER_ERROR_MAP,
    VERIFY_EMAIL_ERROR_MAP,
)

__all__ = [
    "ADMIN_ERROR_MAP",
    "AUTH_ERROR_MAP",
    "CHECK_CODE_ERROR_MAP",
    "GET_ALL_USERS_ERROR_MAP",
    "GET_USER_ERROR_MAP",
    "InvalidEmailError",
    "LOGIN_ERROR_MAP",
    "PROFILE_ERROR_MAP",
    "REFRESH_TOKEN_ERROR_MAP",
    "REGISTER_ERROR_MAP",
    "RESEND_OTP_ERROR_MAP",
    "UPDATE_USER_ERROR_MAP",
    "VERIFY_EMAIL_ERROR_MAP",
]

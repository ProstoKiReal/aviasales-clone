from fastapi import status
from fastapi_error_map import ErrorMap

from user_service.application.usecases.users.errors import (
    AuthenticatedUserNotFoundError,
    EmailAlreadyVerifiedError,
    EmailVerificationTokenExpiredError,
    ForbiddenError,
    InvalidAuthenticationSchemeError,
    InvalidAuthorizationHeaderError,
    InvalidCredentialsError,
    InvalidOtpCodeError,
    InvalidTokenError,
    InvalidTokenPayloadError,
    MissingTokenError,
    UserNotFoundError,
    UsersNotFoundError,
)
from user_service.domain.users.errors import (
    AdminWeakPasswordError,
    EmailAlreadyExistsError,
    UserWeakPasswordError,
)

AUTH_ERROR_MAP: ErrorMap = {
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    InvalidTokenError: status.HTTP_401_UNAUTHORIZED,
    InvalidTokenPayloadError: status.HTTP_401_UNAUTHORIZED,
    InvalidAuthenticationSchemeError: status.HTTP_401_UNAUTHORIZED,
    InvalidAuthorizationHeaderError: status.HTTP_401_UNAUTHORIZED,
    MissingTokenError: status.HTTP_401_UNAUTHORIZED,
    AuthenticatedUserNotFoundError: status.HTTP_401_UNAUTHORIZED,
}

ADMIN_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    ForbiddenError: status.HTTP_403_FORBIDDEN,
}

REGISTER_ERROR_MAP: ErrorMap = {
    EmailAlreadyExistsError: status.HTTP_409_CONFLICT,
    UserWeakPasswordError: status.HTTP_400_BAD_REQUEST,
    AdminWeakPasswordError: status.HTTP_400_BAD_REQUEST,
}

VERIFY_EMAIL_ERROR_MAP: ErrorMap = {
    EmailVerificationTokenExpiredError: status.HTTP_400_BAD_REQUEST,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
}

CHECK_CODE_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    InvalidOtpCodeError: status.HTTP_403_FORBIDDEN,
}

LOGIN_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
}

RESEND_OTP_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
}

RESEND_VERIFICATION_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    EmailAlreadyVerifiedError: status.HTTP_409_CONFLICT,
}

PROFILE_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
}

REFRESH_TOKEN_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    UserNotFoundError: status.HTTP_401_UNAUTHORIZED,
}

UPDATE_USER_ERROR_MAP: ErrorMap = {
    **ADMIN_ERROR_MAP,
    EmailAlreadyExistsError: status.HTTP_409_CONFLICT,
    UserWeakPasswordError: status.HTTP_400_BAD_REQUEST,
    AdminWeakPasswordError: status.HTTP_400_BAD_REQUEST,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
}

GET_ALL_USERS_ERROR_MAP: ErrorMap = {
    **ADMIN_ERROR_MAP,
    UsersNotFoundError: status.HTTP_404_NOT_FOUND,
}

GET_USER_ERROR_MAP: ErrorMap = {
    **ADMIN_ERROR_MAP,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
}

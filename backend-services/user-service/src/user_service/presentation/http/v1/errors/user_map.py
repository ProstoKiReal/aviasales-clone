from fastapi import status
from fastapi_error_map import ErrorMap

from user_service.application.errors import GeocodingError, ObjectStorageError
from user_service.application.usecases.profiles.errors import (
    LocationNotFoundError,
    LocationQueryTooShortError,
)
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
from user_service.domain.profiles.errors import (
    AvatarTooLargeError,
    BioTooLongError,
    EmptyAvatarError,
    InvalidAvatarContentError,
    LocationTooLongError,
    UnsupportedAvatarContentTypeError,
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
    ObjectStorageError: status.HTTP_503_SERVICE_UNAVAILABLE,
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

UPDATE_PROFILE_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    BioTooLongError: status.HTTP_400_BAD_REQUEST,
    LocationTooLongError: status.HTTP_400_BAD_REQUEST,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
    LocationNotFoundError: status.HTTP_400_BAD_REQUEST,
    ObjectStorageError: status.HTTP_503_SERVICE_UNAVAILABLE,
    GeocodingError: status.HTTP_503_SERVICE_UNAVAILABLE,
}

LOCATION_SUGGESTIONS_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    LocationQueryTooShortError: status.HTTP_400_BAD_REQUEST,
    GeocodingError: status.HTTP_503_SERVICE_UNAVAILABLE,
}

AVATAR_ERROR_MAP: ErrorMap = {
    **AUTH_ERROR_MAP,
    EmptyAvatarError: status.HTTP_400_BAD_REQUEST,
    InvalidAvatarContentError: status.HTTP_400_BAD_REQUEST,
    AvatarTooLargeError: status.HTTP_413_CONTENT_TOO_LARGE,
    UnsupportedAvatarContentTypeError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    ObjectStorageError: status.HTTP_503_SERVICE_UNAVAILABLE,
}

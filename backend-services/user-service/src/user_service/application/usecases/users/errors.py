from user_service.application.errors import BaseApplicationError


class UserError(BaseApplicationError):
    pass


class InvalidCredentialsError(UserError):
    def __init__(self) -> None:
        super().__init__("Uncorrect login or password")


class InvalidOtpCodeError(UserError):
    def __init__(self) -> None:
        super().__init__("Not valid code")


class UserNotFoundError(UserError):
    def __init__(self) -> None:
        super().__init__("User not found")


class EmailVerificationTokenExpiredError(UserError):
    def __init__(self) -> None:
        super().__init__("Email verification token expired")


class EmailAlreadyVerifiedError(UserError):
    def __init__(self) -> None:
        super().__init__("Email is already verified")


class UsersNotFoundError(UserError):
    def __init__(self) -> None:
        super().__init__("Not a single user was found")


class InvalidTokenError(UserError):
    def __init__(self) -> None:
        super().__init__("Invalid token")


class InvalidTokenPayloadError(UserError):
    def __init__(self) -> None:
        super().__init__("Invalid token payload")


class InvalidAuthenticationSchemeError(UserError):
    def __init__(self) -> None:
        super().__init__("Invalid authentication scheme")


class InvalidAuthorizationHeaderError(UserError):
    def __init__(self) -> None:
        super().__init__("Invalid authorization header")


class MissingTokenError(UserError):
    def __init__(self) -> None:
        super().__init__("No token provided")


class AuthenticatedUserNotFoundError(UserError):
    def __init__(self) -> None:
        super().__init__("User not found")


class ForbiddenError(UserError):
    def __init__(self) -> None:
        super().__init__("You do not have the necessary permissions.")


class UserNotInArgumentsError(UserError):
    def __init__(self) -> None:
        super().__init__("User not found in arguments.")

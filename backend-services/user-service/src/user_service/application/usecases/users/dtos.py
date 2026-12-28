from dataclasses import dataclass

from user_service.domain.users.entities import User


@dataclass(frozen=True)
class RegisterUserCommand:
    username: str
    email: str
    password: str


@dataclass(frozen=True)
class LoginUserCommand:
    email: str
    password: str


@dataclass(frozen=True)
class CheckCodeCommand:
    otp_code: str


@dataclass(frozen=True)
class UpdateUserCommand:
    username: str | None = None
    email: str | None = None
    password: str | None = None


@dataclass(frozen=True)
class RefreshTokenCommand:
    refresh_token: str


@dataclass(frozen=True)
class AccessTokenDTO:
    access_token: str


@dataclass(frozen=True)
class TokenPairDTO:
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class LogoutCommand:
    access_token: str | None = None
    refresh_token: str | None = None


@dataclass(frozen=True)
class OtpPendingUser:
    user: User

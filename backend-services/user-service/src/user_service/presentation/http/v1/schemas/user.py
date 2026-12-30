import re
import uuid

from pydantic import BaseModel, Field, field_validator

from user_service.domain.users.value_objects import UserRole
from user_service.presentation.http.v1.errors import InvalidEmailError

EMAIL_VALIDATE_PATTERN = r"^\S+@\S+\.\S+$"


class UserEmail(BaseModel):
    email: str = Field(..., max_length=255)

    @field_validator("email", mode="after")
    @classmethod
    def validate_email(cls, value: str) -> str:
        if not re.match(EMAIL_VALIDATE_PATTERN, value):
            raise InvalidEmailError(value)
        return value


class UserBase(UserEmail):
    username: str = Field(..., max_length=30)
    password: str = Field(..., max_length=255)


class UserCreate(UserBase):
    pass


class UserLogin(UserEmail):
    password: str = Field(..., max_length=255)


class UserUpdate(BaseModel):
    username: str | None = Field(None, max_length=30)
    email: str | None = Field(None, max_length=255)
    password: str | None = Field(None, max_length=255)

    @field_validator("email", mode="after")
    @classmethod
    def validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not re.match(EMAIL_VALIDATE_PATTERN, value):
            raise InvalidEmailError(value)
        return value


class UserResponse(UserEmail):
    id: uuid.UUID = Field(...)
    username: str = Field(..., max_length=30)
    role: UserRole = Field(...)
    email_verified: bool = Field(...)


class OTPCode(BaseModel):
    otp_code: str


class VerifyEmailRequest(BaseModel):
    token: uuid.UUID


class AccessToken(BaseModel):
    access_token: str = Field(...)


class TokenBlacklistCheck(BaseModel):
    token: str

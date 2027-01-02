import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class ProfileUpdate(BaseModel):
    username: str | None = Field(None, max_length=30)
    bio: str | None = Field(None, max_length=500)
    location: str | None = Field(None, max_length=100)

    @field_validator("username", mode="after")
    @classmethod
    def validate_username(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            message = "Username must not be empty."
            raise ValueError(message)
        return normalized

    @field_validator("bio", mode="after")
    @classmethod
    def validate_bio(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("location", mode="after")
    @classmethod
    def validate_location(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ProfileResponse(BaseModel):
    user_id: uuid.UUID
    username: str
    bio: str
    location: str | None
    avatar_url: str | None
    created_at: datetime
    updated_at: datetime


class LocationSuggestionResponse(BaseModel):
    label: str
    name: str
    region: str | None
    country: str | None
    latitude: float
    longitude: float

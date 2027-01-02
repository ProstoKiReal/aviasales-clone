import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class UpdateProfileCommand:
    username: str | None = None
    bio: str | None = None
    location: str | None = None


@dataclass(frozen=True)
class ProfileDTO:
    user_id: uuid.UUID
    username: str
    bio: str
    location: str | None
    avatar_url: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class LocationSuggestionDTO:
    label: str
    name: str
    region: str | None
    country: str | None
    latitude: float
    longitude: float

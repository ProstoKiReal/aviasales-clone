import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from user_service.domain.profiles.errors import (
    BioTooLongError,
    LocationTooLongError,
)

MAX_BIO_LENGTH = 500
MAX_LOCATION_LENGTH = 100


@dataclass
class Profile:
    user_id: uuid.UUID
    bio: str = ""
    location: str | None = None
    avatar_key: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        self._validate_bio(self.bio)
        self._validate_location(self.location)

    def change_bio(self, bio: str) -> None:
        self._validate_bio(bio)
        if self.bio == bio:
            return
        self.bio = bio
        self._touch()

    def change_location(self, location: str | None) -> None:
        self._validate_location(location)
        if self.location == location:
            return
        self.location = location
        self._touch()

    def set_avatar(self, avatar_key: str) -> None:
        if self.avatar_key == avatar_key:
            return
        self.avatar_key = avatar_key
        self._touch()

    def remove_avatar(self) -> None:
        if self.avatar_key is None:
            return
        self.avatar_key = None
        self._touch()

    @staticmethod
    def _validate_bio(bio: str) -> None:
        if len(bio) > MAX_BIO_LENGTH:
            raise BioTooLongError(MAX_BIO_LENGTH)

    @staticmethod
    def _validate_location(location: str | None) -> None:
        if location is not None and len(location) > MAX_LOCATION_LENGTH:
            raise LocationTooLongError(MAX_LOCATION_LENGTH)

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)

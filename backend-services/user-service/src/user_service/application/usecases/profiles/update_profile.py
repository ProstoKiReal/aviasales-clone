import re

from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import (
    ProfileRepository,
    UserRepository,
)
from user_service.application.ports.geocoding import Geocoder
from user_service.application.ports.storage import ObjectStorage
from user_service.application.usecases.profiles.dtos import (
    ProfileDTO,
    UpdateProfileCommand,
)
from user_service.application.usecases.profiles.errors import LocationNotFoundError
from user_service.application.usecases.users.errors import UserNotFoundError
from user_service.domain.profiles.entities import Profile
from user_service.domain.users.entities import User

LOCATION_SEARCH_LIMIT = 5


def _normalize_location(value: str) -> str:
    normalized = re.sub(r"\s+", " ", value.strip().casefold())
    return re.sub(r"\s*,\s*", ", ", normalized)


class UpdateProfileUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        user_repository: UserRepository,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        bucket: str,
        presigned_url_ttl_seconds: int,
        geocoder: Geocoder,
    ) -> None:
        self.tx_manager = tx_manager
        self.user_repository = user_repository
        self.profile_repository = profile_repository
        self.storage = storage
        self.bucket = bucket
        self.presigned_url_ttl_seconds = presigned_url_ttl_seconds
        self.geocoder = geocoder

    async def __call__(
        self,
        user: User,
        command: UpdateProfileCommand,
    ) -> ProfileDTO:
        resolved_location = (
            await self._resolve_location(
                command.location,
            )
            if command.location is not None
            else None
        )

        async with self.tx_manager:
            existing_user = await self.user_repository.get(user.id)
            if existing_user is None:
                raise UserNotFoundError()

            profile = await self.profile_repository.get(user.id)
            is_new_profile = profile is None
            if profile is None:
                profile = Profile(user_id=user.id)

            self._apply_profile_changes(profile, command, resolved_location)

            if command.username is not None:
                existing_user.change_username(command.username)
                updated_user = await self.user_repository.update(
                    existing_user.id,
                    existing_user,
                )
                if updated_user is None:
                    raise UserNotFoundError()
                existing_user = updated_user

            if is_new_profile:
                profile = await self.profile_repository.create(profile)
            else:
                profile = await self.profile_repository.update(profile)

            await self.tx_manager.commit()

        return await self._to_profile_dto(profile, existing_user)

    async def _resolve_location(self, location: str) -> str | None:
        trimmed = location.strip()
        if not trimmed:
            return None

        candidates = await self.geocoder.search(trimmed, LOCATION_SEARCH_LIMIT)
        normalized = _normalize_location(trimmed)
        for candidate in candidates:
            if normalized in (
                _normalize_location(candidate.label),
                _normalize_location(candidate.name),
            ):
                return candidate.label
        raise LocationNotFoundError()

    @staticmethod
    def _apply_profile_changes(
        profile: Profile,
        command: UpdateProfileCommand,
        resolved_location: str | None,
    ) -> None:
        if command.bio is not None:
            profile.change_bio(command.bio.strip())
        if command.location is not None:
            profile.change_location(resolved_location)

    async def _to_profile_dto(self, profile: Profile, user: User) -> ProfileDTO:
        avatar_url = None
        if profile.avatar_key is not None:
            avatar_url = await self.storage.get_presigned_url(
                bucket=self.bucket,
                key=profile.avatar_key,
                expires_in=self.presigned_url_ttl_seconds,
            )
        return ProfileDTO(
            user_id=user.id,
            username=user.username,
            bio=profile.bio,
            location=profile.location,
            avatar_url=avatar_url,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

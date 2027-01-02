from user_service.application.ports.database.repositories import ProfileRepository
from user_service.application.ports.storage import ObjectStorage
from user_service.application.usecases.profiles.dtos import ProfileDTO
from user_service.domain.profiles.entities import Profile
from user_service.domain.users.entities import User


class GetProfileUseCase:
    def __init__(
        self,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        bucket: str,
        presigned_url_ttl_seconds: int,
    ) -> None:
        self.profile_repository = profile_repository
        self.storage = storage
        self.bucket = bucket
        self.presigned_url_ttl_seconds = presigned_url_ttl_seconds

    async def __call__(self, user: User) -> ProfileDTO:
        profile = await self.profile_repository.get(user.id)
        if profile is None:
            profile = Profile(user_id=user.id)
        return await self._to_profile_dto(profile, user)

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

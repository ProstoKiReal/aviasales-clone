import logging
import uuid

from user_service.application.errors import ObjectStorageError
from user_service.application.ports.database import TXManager
from user_service.application.ports.database.repositories import ProfileRepository
from user_service.application.ports.storage import ObjectStorage
from user_service.application.usecases.profiles.dtos import ProfileDTO
from user_service.domain.profiles.entities import Profile
from user_service.domain.profiles.value_objects import (
    MAX_AVATAR_SIZE_BYTES,
    AvatarImage,
)
from user_service.domain.users.entities import User

logger = logging.getLogger(__name__)


class UploadAvatarUseCase:
    def __init__(
        self,
        tx_manager: TXManager,
        profile_repository: ProfileRepository,
        storage: ObjectStorage,
        bucket: str,
        presigned_url_ttl_seconds: int,
        max_avatar_size_bytes: int = MAX_AVATAR_SIZE_BYTES,
    ) -> None:
        self.tx_manager = tx_manager
        self.profile_repository = profile_repository
        self.storage = storage
        self.bucket = bucket
        self.presigned_url_ttl_seconds = presigned_url_ttl_seconds
        self.max_avatar_size_bytes = max_avatar_size_bytes

    async def __call__(
        self,
        user: User,
        content: bytes,
        content_type: str | None,
    ) -> ProfileDTO:
        avatar = AvatarImage(
            content=content,
            content_type=content_type,
            max_size_bytes=self.max_avatar_size_bytes,
        )
        new_key = f"avatars/{user.id}/{uuid.uuid4().hex}.{avatar.extension}"
        assert avatar.content_type is not None

        await self.storage.upload(
            bucket=self.bucket,
            key=new_key,
            data=avatar.content,
            content_type=avatar.content_type,
        )

        old_key: str | None = None
        try:
            async with self.tx_manager:
                profile = await self.profile_repository.get(user.id)
                is_new_profile = profile is None
                if profile is None:
                    profile = Profile(user_id=user.id)
                old_key = profile.avatar_key
                profile.set_avatar(new_key)

                if is_new_profile:
                    profile = await self.profile_repository.create(profile)
                else:
                    profile = await self.profile_repository.update(profile)

                await self.tx_manager.commit()
        except Exception:
            await self._delete_object_best_effort(new_key)
            raise

        if old_key is not None and old_key != new_key:
            await self._delete_object_best_effort(old_key)

        return await self._to_profile_dto(profile, user)

    async def _delete_object_best_effort(self, key: str) -> None:
        try:
            await self.storage.delete(bucket=self.bucket, key=key)
        except ObjectStorageError:
            logger.warning("Failed to delete avatar object %s", key, exc_info=True)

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

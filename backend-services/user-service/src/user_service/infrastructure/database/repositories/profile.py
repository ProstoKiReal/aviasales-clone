import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from user_service.application.ports.database.repositories import ProfileRepository
from user_service.domain.profiles.entities import Profile
from user_service.infrastructure.database.models.profile import ProfileModel, profiles_table


class AlchemyProfileRepository(ProfileRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: uuid.UUID) -> Profile | None:
        query = select(ProfileModel).where(profiles_table.c.user_id == user_id)
        result = await self.session.execute(query)
        model = result.scalar_one_or_none()
        return self._to_domain(model) if model is not None else None

    async def create(self, profile: Profile) -> Profile:
        model = self._to_model(profile)
        self.session.add(model)
        await self.session.flush()
        return profile

    async def update(self, profile: Profile) -> Profile:
        model = await self.session.get_one(ProfileModel, profile.user_id)
        model.bio = profile.bio
        model.location = profile.location
        model.avatar_key = profile.avatar_key
        model.updated_at = profile.updated_at
        self.session.add(model)
        await self.session.flush()
        return profile

    @staticmethod
    def _to_domain(model: ProfileModel) -> Profile:
        return Profile(
            user_id=model.user_id,
            bio=model.bio,
            location=model.location,
            avatar_key=model.avatar_key,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_model(domain: Profile) -> ProfileModel:
        return ProfileModel(
            user_id=domain.user_id,
            bio=domain.bio,
            location=domain.location,
            avatar_key=domain.avatar_key,
            created_at=domain.created_at,
            updated_at=domain.updated_at,
        )

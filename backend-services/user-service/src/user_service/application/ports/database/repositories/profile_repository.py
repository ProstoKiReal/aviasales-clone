import uuid
from typing import Protocol

from user_service.domain.profiles.entities import Profile


class ProfileRepository(Protocol):
    async def get(self, user_id: uuid.UUID) -> Profile | None: ...

    async def create(self, profile: Profile) -> Profile: ...

    async def update(self, profile: Profile) -> Profile: ...

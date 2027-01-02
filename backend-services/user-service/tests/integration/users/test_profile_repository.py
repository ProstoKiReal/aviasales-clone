import uuid

from user_service.domain.profiles.entities import Profile
from user_service.domain.users.entities import User
from user_service.infrastructure.database.repositories import (
    AlchemyProfileRepository,
    AlchemyUserRepository,
)


async def test_profile_repository_crud(session):
    users = AlchemyUserRepository(session)
    profiles = AlchemyProfileRepository(session)
    user = User(
        username="traveller",
        email="traveller@example.com",
        password_hash="hash",
    )
    await users.create(user)
    profile = Profile(user_id=user.id)

    assert await profiles.get(user.id) is None

    created = await profiles.create(profile)
    assert created == profile
    await session.commit()

    found = await profiles.get(user.id)
    assert found == profile

    found.bio = "about me"
    found.location = "Moscow"
    found.avatar_key = "avatars/key.png"
    updated = await profiles.update(found)
    assert updated == found
    await session.commit()

    reloaded = await profiles.get(user.id)
    assert reloaded is not None
    assert reloaded.bio == "about me"
    assert reloaded.location == "Moscow"
    assert reloaded.avatar_key == "avatars/key.png"


async def test_profile_repository_returns_none_for_missing_rows(session):
    repository = AlchemyProfileRepository(session)
    missing_id = uuid.uuid4()

    assert await repository.get(missing_id) is None

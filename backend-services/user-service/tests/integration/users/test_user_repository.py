import uuid
from dataclasses import replace

from user_service.domain.users.entities import User
from user_service.infrastructure.database.repositories.user import (
    AlchemyUserRepository,
)


def _make_user() -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
    )


async def test_user_repository_crud_methods(session):
    repository = AlchemyUserRepository(session)
    user = _make_user()

    created = await repository.create(user)
    assert created == user
    await session.commit()

    found = await repository.get(user.id)
    assert found == user

    found_by_email = await repository.get_user_by_email(user.email)
    assert found_by_email == user

    found_by_token = await repository.get_user_by_email_token(user.token)
    assert found_by_token == user

    all_users = await repository.get_all(offset=0, limit=20)
    assert all_users == [user]

    updated_user = replace(
        user,
        username="updated",
        email="updated@example.com",
        email_verified=True,
    )
    updated = await repository.update(user.id, updated_user)
    assert updated == updated_user
    await session.commit()

    await repository.set_otp_secret(updated_user, "secret-value")
    await session.commit()
    assert await repository.get_otp_secret(user.id) == "secret-value"


async def test_user_repository_returns_none_for_missing_rows(session):
    repository = AlchemyUserRepository(session)
    missing_id = uuid.uuid4()

    assert await repository.get(missing_id) is None
    assert await repository.get_user_by_email("missing@example.com") is None
    assert await repository.get_user_by_email_token(uuid.uuid4()) is None
    assert await repository.update(missing_id, _make_user()) is None
    assert await repository.get_otp_secret(missing_id) is None

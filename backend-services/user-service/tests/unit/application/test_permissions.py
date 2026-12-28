import uuid

import pytest

from user_service.application.permissions import (
    ensure_user_access,
    require_roles,
)
from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UserNotInArgumentsError,
)
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


def _make_user(role: UserRole) -> User:
    return User(
        username="testuser",
        email="test@example.com",
        password_hash="hash",
        role=role,
    )


async def test_require_roles_allows_user_with_allowed_role():
    @require_roles([UserRole.ADMIN])
    async def handler(user):
        return "ok"

    result = await handler(user=_make_user(UserRole.ADMIN))

    assert result == "ok"


async def test_require_roles_rejects_user_with_disallowed_role():
    @require_roles([UserRole.ADMIN])
    async def handler(user):
        return "ok"

    with pytest.raises(ForbiddenError):
        await handler(user=_make_user(UserRole.USER))


async def test_require_roles_rejects_missing_user_argument():
    @require_roles([UserRole.ADMIN])
    async def handler(user=None):
        return "ok"

    with pytest.raises(UserNotInArgumentsError):
        await handler()


def test_ensure_user_access_allows_owner():
    user = _make_user(UserRole.USER)

    ensure_user_access(user.id, user)


def test_ensure_user_access_rejects_foreign_user():
    owner = _make_user(UserRole.USER)
    foreign_user = _make_user(UserRole.USER)

    with pytest.raises(ForbiddenError):
        ensure_user_access(owner.id, foreign_user)

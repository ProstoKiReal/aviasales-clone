import uuid
from functools import wraps
from inspect import signature

from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UserNotInArgumentsError,
)
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole


def require_roles(allowed_roles: list[UserRole]):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            bound = signature(func).bind(*args, **kwargs)
            user = bound.arguments.get("user")

            if user is None:
                raise UserNotInArgumentsError()

            if not user or user.role not in allowed_roles:
                raise ForbiddenError()
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def ensure_user_access(user_id: uuid.UUID, current_user: User) -> None:
    if current_user.id != user_id:
        raise ForbiddenError()

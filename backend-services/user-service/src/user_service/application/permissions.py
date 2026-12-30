import uuid
from collections.abc import Awaitable, Callable
from functools import wraps
from inspect import signature
from typing import ParamSpec, TypeVar

from user_service.application.usecases.users.errors import (
    ForbiddenError,
    UserNotInArgumentsError,
)
from user_service.domain.users.entities import User
from user_service.domain.users.value_objects import UserRole

P = ParamSpec("P")
R = TypeVar("R")


def require_roles(
    allowed_roles: list[UserRole],
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    def decorator(
        func: Callable[P, Awaitable[R]],
    ) -> Callable[P, Awaitable[R]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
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

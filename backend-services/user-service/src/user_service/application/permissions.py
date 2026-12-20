from functools import wraps
from inspect import signature

from fastapi import HTTPException, status

from user_service.domain.users.value_objects import UserRole


def require_roles(allowed_roles: list[UserRole]):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            bound = signature(func).bind(*args, **kwargs)
            user = bound.arguments.get("user")

            if user is None:
                raise KeyError("User not found in arguments.")

            if not user or user.role not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have the necessary permissions.",
                )
            return await func(*args, **kwargs)

        return wrapper

    return decorator

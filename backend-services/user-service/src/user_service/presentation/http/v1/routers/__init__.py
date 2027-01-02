from user_service.presentation.http.v1.routers.dev_router import (
    router as dev_router,
)
from user_service.presentation.http.v1.routers.profile_router import (
    router as profile_router,
)
from user_service.presentation.http.v1.routers.user_router import (
    router as user_router,
)

__all__ = [
    "dev_router",
    "profile_router",
    "user_router",
]

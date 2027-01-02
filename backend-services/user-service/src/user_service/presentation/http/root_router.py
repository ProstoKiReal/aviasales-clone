from fastapi import APIRouter

from user_service.presentation.http.v1.routers import (
    dev_router,
    profile_router,
    user_router,
)

v1_router = APIRouter(prefix="/v1")
v1_router.include_router(dev_router)
v1_router.include_router(profile_router)
v1_router.include_router(user_router)

root_router = APIRouter(prefix="/api")
root_router.include_router(v1_router)

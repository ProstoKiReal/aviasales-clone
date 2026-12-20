from dishka import AsyncContainer, Provider
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from user_service.application.utils.jwt_utils import validate_jwt_keys
from user_service.setup.di.providers.registry import get_providers
from user_service.setup.setup import (
    configure_app,
    create_app,
    create_async_container,
)
from user_service.presentation.http.root_router import root_router


def make_app(*di_providers: Provider) -> FastAPI:
    validate_jwt_keys()
    app: FastAPI = create_app()

    configure_app(app=app, root_router=root_router)

    providers = get_providers()

    async_container: AsyncContainer = create_async_container(
        [
            *providers,
            *di_providers,
        ]
    )
    setup_dishka(container=async_container, app=app)

    return app

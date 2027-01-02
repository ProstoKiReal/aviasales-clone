from dishka import AsyncContainer, Provider
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI

from user_service.config import create_config
from user_service.presentation.http.root_router import root_router
from user_service.setup.di.providers.registry import get_providers
from user_service.setup.observability import (
    RequestContextMiddleware,
    configure_logging,
    setup_tracing,
)
from user_service.setup.setup import (
    configure_app,
    create_app,
    create_async_container,
)


def make_app(*di_providers: Provider) -> FastAPI:
    config = create_config()
    configure_logging(config)

    app: FastAPI = create_app()
    app.add_middleware(RequestContextMiddleware, service=config.app.NAME)
    setup_tracing(app, config)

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

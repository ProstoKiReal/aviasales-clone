from collections.abc import Iterable

from dishka import Provider, make_async_container
from fastapi import APIRouter, FastAPI

from user_service.infrastructure.outbox import configure_outbox
from user_service.setup.config import Config, create_config


def create_app() -> FastAPI:
    return FastAPI()


def create_async_container(providers: Iterable[Provider]):
    config = create_config()
    return make_async_container(
        *providers,
        context={Config: config},
    )


def configure_app(app: FastAPI, root_router: APIRouter) -> None:
    app.include_router(root_router)
    configure_outbox(app)

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from user_service.config import create_config
from user_service.infrastructure.outbox import (
    OutboxInfrastructure,
    create_outbox_infrastructure,
)


def configure_outbox(app: FastAPI) -> OutboxInfrastructure:
    config = create_config()
    infrastructure = create_outbox_infrastructure(config)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        await infrastructure.rabbit_broker.start()
        await infrastructure.outbox_broker.start()
        try:
            yield
        finally:
            await infrastructure.outbox_broker.stop()
            await infrastructure.rabbit_broker.stop()

    app.router.lifespan_context = lifespan
    return infrastructure

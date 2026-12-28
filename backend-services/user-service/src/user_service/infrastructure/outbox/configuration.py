from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from fastapi import FastAPI
from faststream.rabbit import RabbitBroker, RabbitRouter
from faststream_outbox import OutboxBroker, OutboxRouter
from sqlalchemy.ext.asyncio import AsyncEngine

from user_service.infrastructure.database.engine import create_engine
from user_service.infrastructure.database.models.outbox import outbox_table
from user_service.infrastructure.outbox.relay import register_event_relays
from user_service.setup.config import Config, create_config


@dataclass(frozen=True)
class OutboxInfrastructure:
    engine: AsyncEngine
    outbox_broker: OutboxBroker
    rabbit_broker: RabbitBroker


def create_outbox_infrastructure(config: Config) -> OutboxInfrastructure:
    engine = create_engine(config)
    outbox_broker = OutboxBroker(
        engine,
        outbox_table=outbox_table,
    )
    rabbit_broker = RabbitBroker(config.rabbitmq.URL)

    outbox_router = OutboxRouter()
    rabbit_router = RabbitRouter()

    register_event_relays(
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )
    include_outbox_routers(
        outbox_broker=outbox_broker,
        rabbit_broker=rabbit_broker,
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )

    return OutboxInfrastructure(
        engine=engine,
        outbox_broker=outbox_broker,
        rabbit_broker=rabbit_broker,
    )


def include_outbox_routers(
    outbox_broker: OutboxBroker,
    rabbit_broker: RabbitBroker,
    outbox_router: OutboxRouter,
    rabbit_router: RabbitRouter,
) -> None:
    outbox_broker.include_router(outbox_router)
    rabbit_broker.include_router(rabbit_router)


def configure_outbox(app: FastAPI) -> OutboxInfrastructure:
    config = create_config()
    infrastructure = create_outbox_infrastructure(config)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await infrastructure.rabbit_broker.start()
        await infrastructure.outbox_broker.start()
        try:
            yield
        finally:
            await infrastructure.outbox_broker.stop()
            await infrastructure.rabbit_broker.stop()

    app.router.lifespan_context = lifespan
    return infrastructure

from dataclasses import dataclass

from fastapi import FastAPI
from faststream.rabbit.fastapi import RabbitRouter
from faststream_outbox import OutboxBroker
from faststream_outbox.fastapi import OutboxRouter
from sqlalchemy.ext.asyncio import AsyncEngine

from user_service.infrastructure.database.engine import create_engine
from user_service.infrastructure.database.models.outbox import outbox_table
from user_service.infrastructure.outbox.relay import register_event_relays
from user_service.setup.config import Config, create_config


@dataclass(frozen=True)
class OutboxInfrastructure:
    engine: AsyncEngine
    outbox_router: OutboxRouter
    rabbit_router: RabbitRouter
    outbox_broker: OutboxBroker


def create_outbox_infrastructure(config: Config) -> OutboxInfrastructure:
    engine = create_engine(config)
    outbox_router = OutboxRouter(
        engine,
        outbox_table=outbox_table,
        schema_url=None,
    )
    rabbit_router = RabbitRouter(
        config.rabbitmq.URL,
        schema_url=None,
    )

    register_event_relays(
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )

    return OutboxInfrastructure(
        engine=engine,
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
        outbox_broker=outbox_router.broker,
    )


def configure_outbox(app: FastAPI) -> OutboxInfrastructure:
    config = create_config()
    infrastructure = create_outbox_infrastructure(config)
    app.include_router(infrastructure.outbox_router)
    app.include_router(infrastructure.rabbit_router)
    return infrastructure

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from fastapi import FastAPI
from faststream.rabbit import RabbitRouter
from faststream_outbox import OutboxRouter

from user_service.infrastructure.outbox import configuration as outbox_configuration
from user_service.setup import outbox as configuration


def test_include_outbox_routers():
    outbox_broker = MagicMock()
    rabbit_broker = MagicMock()
    outbox_router = MagicMock(spec=OutboxRouter)
    rabbit_router = MagicMock(spec=RabbitRouter)

    outbox_configuration.include_outbox_routers(
        outbox_broker=outbox_broker,
        rabbit_broker=rabbit_broker,
        outbox_router=outbox_router,
        rabbit_router=rabbit_router,
    )

    outbox_broker.include_router.assert_called_once_with(outbox_router)
    rabbit_broker.include_router.assert_called_once_with(rabbit_router)


async def test_configure_outbox_starts_and_stops_brokers(monkeypatch):
    outbox_broker = AsyncMock()
    rabbit_broker = AsyncMock()
    infrastructure = SimpleNamespace(
        outbox_broker=outbox_broker,
        rabbit_broker=rabbit_broker,
    )
    monkeypatch.setattr(
        configuration,
        "create_outbox_infrastructure",
        lambda _config: infrastructure,
    )
    app = FastAPI()

    configuration.configure_outbox(app)
    async with app.router.lifespan_context(app):
        outbox_broker.start.assert_awaited_once()
        rabbit_broker.start.assert_awaited_once()
        outbox_broker.stop.assert_not_awaited()
        rabbit_broker.stop.assert_not_awaited()

    outbox_broker.stop.assert_awaited_once()
    rabbit_broker.stop.assert_awaited_once()


async def test_configure_outbox_stops_brokers_on_error(monkeypatch):
    outbox_broker = AsyncMock()
    rabbit_broker = AsyncMock()
    infrastructure = SimpleNamespace(
        outbox_broker=outbox_broker,
        rabbit_broker=rabbit_broker,
    )
    monkeypatch.setattr(
        configuration,
        "create_outbox_infrastructure",
        lambda _config: infrastructure,
    )
    app = FastAPI()
    configuration.configure_outbox(app)

    try:
        async with app.router.lifespan_context(app):
            raise RuntimeError("startup failed")
    except RuntimeError:
        pass

    # Assert
    outbox_broker.stop.assert_awaited_once()
    rabbit_broker.stop.assert_awaited_once()

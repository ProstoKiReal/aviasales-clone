from types import SimpleNamespace

from user_service.infrastructure.database.engine import (
    create_engine,
    create_session_factory,
)


async def test_create_engine_and_session_factory():
    config = SimpleNamespace(
        database=SimpleNamespace(
            URL="postgresql+asyncpg://user:password@localhost/db",
        ),
    )

    engine = create_engine(config)
    session_factory = create_session_factory(engine)

    assert engine.url.drivername == "postgresql+asyncpg"
    assert callable(session_factory)
    await engine.dispose()

from collections.abc import Iterable

from dishka import Provider
from dishka.integrations.fastapi import FastapiProvider

from user_service.setup.di.providers import (
    AuthProvider,
    DatabaseProvider,
    EventPublisherProvider,
    GeocodingProvider,
    RedisProvider,
    RepositoryProvider,
    SecurityProvider,
    StorageProvider,
    UseCaseProvider,
)


def get_providers() -> Iterable[Provider]:
    return (
        DatabaseProvider(),
        AuthProvider(),
        EventPublisherProvider(),
        GeocodingProvider(),
        RedisProvider(),
        SecurityProvider(),
        StorageProvider(),
        UseCaseProvider(),
        RepositoryProvider(),
        FastapiProvider(),
    )

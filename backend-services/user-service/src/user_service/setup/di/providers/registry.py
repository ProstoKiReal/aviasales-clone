from collections.abc import Iterable

from dishka import Provider
from dishka.integrations.fastapi import FastapiProvider

from user_service.setup.di.providers import (
    AuthProvider,
    DatabaseProvider,
    EventPublisherProvider,
    RepositoryProvider,
    UseCaseProvider,
    UtilsProvider,
)


def get_providers() -> Iterable[Provider]:
    return (
        DatabaseProvider(),
        AuthProvider(),
        EventPublisherProvider(),
        UtilsProvider(),
        UseCaseProvider(),
        RepositoryProvider(),
        FastapiProvider(),
    )

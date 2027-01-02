from dishka import Provider, Scope, provide

from user_service.application.ports.storage import ObjectStorage
from user_service.config import Config
from user_service.infrastructure.storage import S3ObjectStorage


class StorageProvider(Provider):
    scope = Scope.APP

    @provide
    def get_object_storage(self, config: Config) -> ObjectStorage:
        return S3ObjectStorage(config.s3)

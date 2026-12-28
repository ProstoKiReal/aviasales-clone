from sqlalchemy.orm import registry

from user_service.infrastructure.database.models.metadata import metadata

mapper_registry = registry(metadata=metadata)

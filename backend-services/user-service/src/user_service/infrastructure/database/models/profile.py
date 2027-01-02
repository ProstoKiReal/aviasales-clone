import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import UUID, Column, DateTime, ForeignKey, String, Table, Text, func

from user_service.infrastructure.database.models.metadata import metadata
from user_service.infrastructure.database.models.registry import mapper_registry

profiles_table = Table(
    "profiles",
    metadata,
    Column(
        "user_id",
        UUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "bio",
        Text,
        default="",
        server_default="",
        nullable=False,
    ),
    Column(
        "location",
        String(100),
        nullable=True,
    ),
    Column(
        "avatar_key",
        String(512),
        nullable=True,
    ),
    Column(
        "created_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
    Column(
        "updated_at",
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    ),
)


@dataclass
class ProfileModel:
    user_id: uuid.UUID
    bio: str
    location: str | None
    avatar_key: str | None
    created_at: datetime
    updated_at: datetime


mapper_registry.map_imperatively(ProfileModel, profiles_table)

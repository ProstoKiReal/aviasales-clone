import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import (
    UUID,
    Boolean,
    Column,
    DateTime,
    String,
    Table,
    func,
)
from sqlalchemy import Enum as SQLEnum

from user_service.domain.users.value_objects import UserRole
from user_service.infrastructure.database.models.metadata import metadata
from user_service.infrastructure.database.models.registry import mapper_registry

users_table = Table(
    "users",
    metadata,
    Column(
        "id",
        UUID,
        primary_key=True,
    ),
    Column(
        "username",
        String(255),
        nullable=False,
    ),
    Column(
        "email",
        String(255),
        nullable=False,
        unique=True,
    ),
    Column(
        "password_hash",
        String(255),
        nullable=False,
    ),
    Column(
        "role",
        SQLEnum(UserRole, name="userroleenum"),
        default=UserRole.USER,
        server_default=UserRole.USER.name,
        nullable=False,
    ),
    Column(
        "email_verified",
        Boolean,
        default=False,
        nullable=False,
    ),
    Column(
        "token",
        UUID(),
        default=uuid.uuid4,
        nullable=False,
        unique=True,
    ),
    Column(
        "token_issued_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
    Column(
        "otp_secret",
        String(),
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
class UserModel:
    id: uuid.UUID
    username: str
    email: str
    password_hash: str
    role: UserRole
    email_verified: bool
    token: uuid.UUID
    otp_secret: str | None
    created_at: datetime
    updated_at: datetime
    token_issued_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )


mapper_registry.map_imperatively(UserModel, users_table)

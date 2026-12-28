import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from user_service.domain.users.value_objects import UserRole


@dataclass
class User:
    username: str
    email: str
    password_hash: str
    role: UserRole = UserRole.USER
    email_verified: bool = False
    token: uuid.UUID = field(default_factory=uuid.uuid4)
    token_issued_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    otp_secret: str | None = None
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc),
    )

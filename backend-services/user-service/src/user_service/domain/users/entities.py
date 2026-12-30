import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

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
        default_factory=lambda: datetime.now(UTC),
    )
    otp_secret: str | None = None
    id: uuid.UUID = field(default_factory=uuid.uuid4)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )

    def change_username(self, username: str) -> None:
        self.username = username
        self._touch()

    def change_email(self, email: str, now: datetime | None = None) -> None:
        if self.email == email:
            return

        current_time = now or datetime.now(UTC)
        self.email = email
        self.email_verified = False
        self.token = uuid.uuid4()
        self.token_issued_at = current_time
        self.updated_at = current_time

    def change_password_hash(self, password_hash: str) -> None:
        self.password_hash = password_hash
        self._touch()

    def verify_email(self, now: datetime | None = None) -> None:
        current_time = now or datetime.now(UTC)
        self.email_verified = True
        self.token = uuid.uuid4()
        self.token_issued_at = current_time
        self.updated_at = current_time

    def renew_email_verification_token(
        self,
        now: datetime | None = None,
    ) -> None:
        current_time = now or datetime.now(UTC)
        self.token = uuid.uuid4()
        self.token_issued_at = current_time
        self.updated_at = current_time

    def set_otp_secret(self, otp_secret: str | None) -> None:
        self.otp_secret = otp_secret
        self._touch()

    def is_email_verification_token_expired(
        self,
        ttl_minutes: int,
        now: datetime | None = None,
    ) -> bool:
        expires_at = self.token_issued_at + timedelta(minutes=ttl_minutes)
        return expires_at < (now or datetime.now(UTC))

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)

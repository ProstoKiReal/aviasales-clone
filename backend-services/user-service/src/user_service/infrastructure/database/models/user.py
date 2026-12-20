import uuid

from sqlalchemy import UUID, Boolean
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from user_service.infrastructure.database.models.base import Base
from user_service.domain.users.value_objects import UserRole




class User(Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
    )
    password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(
            UserRole,
            name="userroleenum",
            values_callable=lambda enum: [e.value for e in enum],
        ),
        default=UserRole.USER,
        nullable=False,
    )
    email_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    token: Mapped[uuid.UUID] = mapped_column(
        UUID(),
        default=uuid.uuid4,
        nullable=True,
    )
    otp_secret: Mapped[str] = mapped_column(
        String(),
        nullable=True,
    )

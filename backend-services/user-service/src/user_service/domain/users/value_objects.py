import re
from dataclasses import dataclass
from enum import Enum

from user_service.domain.users.errors import (
    AdminWeakPasswordError,
    UserWeakPasswordError,
)


class UserRole(Enum):
    USER = "user"
    ADMIN = "admin"


@dataclass(frozen=True)
class Password:
    value: str
    role: UserRole = UserRole.USER

    def __post_init__(self) -> None:
        has_uppercase = bool(re.search(r"[A-Z]", self.value))
        has_digit = bool(re.search(r"[0-9]", self.value))
        admin_required_psw_len = len(self.value) >= 12
        user_required_psw_len = len(self.value) >= 8
        has_special = bool(re.search(r'[!@#$%^&*(),.?":{}|<>]', self.value))
        base_psw_requirements = has_digit and has_special and has_uppercase

        if self.role == UserRole.ADMIN:
            if not (admin_required_psw_len and base_psw_requirements):
                raise AdminWeakPasswordError()
        else:
            if not (user_required_psw_len and base_psw_requirements):
                raise UserWeakPasswordError()

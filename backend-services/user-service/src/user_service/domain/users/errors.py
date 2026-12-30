from user_service.domain.common.errors import BaseDomainError


class BaseUserDomainError(BaseDomainError):
    pass


class UserWeakPasswordError(BaseUserDomainError):
    def __init__(self) -> None:
        super().__init__(
            "Password is too weak. Use number, digits, special characters. "
            "Len mast be more then 8 or equal.",
        )


class AdminWeakPasswordError(BaseUserDomainError):
    def __init__(self) -> None:
        super().__init__(
            "Password is too weak. Use number, digits, special characters. "
            "Len mast be more then 12 or equal.",
        )


class EmailAlreadyExistsError(BaseUserDomainError):
    def __init__(self) -> None:
        super().__init__("Email already exists.")

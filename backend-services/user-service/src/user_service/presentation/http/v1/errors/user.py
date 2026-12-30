from user_service.presentation.errors import BasePresentationError


class InvalidEmailError(BasePresentationError, ValueError):
    def __init__(self, value: str) -> None:
        super().__init__(f"{value} is not correct email")

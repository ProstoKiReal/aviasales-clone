from user_service.application.errors import BaseApplicationError


class LocationQueryTooShortError(BaseApplicationError):
    def __init__(self) -> None:
        super().__init__("Location query is too short")


class LocationNotFoundError(BaseApplicationError):
    def __init__(self) -> None:
        super().__init__("Location not found")

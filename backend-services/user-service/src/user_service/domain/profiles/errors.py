from user_service.domain.common.errors import BaseDomainError


class BaseProfileDomainError(BaseDomainError):
    pass


class BioTooLongError(BaseProfileDomainError):
    def __init__(self, max_length: int) -> None:
        super().__init__(f"Bio must be at most {max_length} characters long.")


class LocationTooLongError(BaseProfileDomainError):
    def __init__(self, max_length: int) -> None:
        super().__init__(f"Location must be at most {max_length} characters long.")


class EmptyAvatarError(BaseProfileDomainError):
    def __init__(self) -> None:
        super().__init__("Avatar file is empty.")


class AvatarTooLargeError(BaseProfileDomainError):
    def __init__(self, max_size_bytes: int) -> None:
        super().__init__(f"Avatar file must be at most {max_size_bytes} bytes.")


class UnsupportedAvatarContentTypeError(BaseProfileDomainError):
    def __init__(self, content_type: str | None = None) -> None:
        allowed = "image/jpeg, image/png, image/webp"
        if content_type:
            message = f"Unsupported avatar content type '{content_type}'. Allowed: {allowed}."
        else:
            message = f"Unsupported avatar content type. Allowed: {allowed}."
        super().__init__(message)


class InvalidAvatarContentError(BaseProfileDomainError):
    def __init__(self) -> None:
        super().__init__("Avatar file content does not match a supported image format.")

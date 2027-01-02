class BaseApplicationError(Exception):
    pass


class TokenDecodeError(BaseApplicationError):
    pass


class InvalidJWTKeyError(BaseApplicationError, TypeError):
    def __init__(self) -> None:
        super().__init__("JWT public key must be RSA")


class ObjectStorageError(BaseApplicationError):
    def __init__(self, message: str = "Object storage is unavailable") -> None:
        super().__init__(message)


class GeocodingError(BaseApplicationError):
    def __init__(self) -> None:
        super().__init__("Geocoding service is unavailable")

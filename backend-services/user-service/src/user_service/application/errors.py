class BaseApplicationError(Exception):
    pass


class TokenDecodeError(BaseApplicationError):
    pass


class InvalidJWTKeyError(BaseApplicationError, TypeError):
    def __init__(self) -> None:
        super().__init__("JWT public key must be RSA")

import uuid
from typing import Protocol

from user_service.application.usecases.users.dtos import TokenPairDTO


class TokenService(Protocol):
    def create_access_token(
        self,
        data: dict[str, object],
        expire_minutes: int | None = None,
        token_type: str = "access",
    ) -> str: ...

    def create_refresh_token(self, data: dict[str, object]) -> str: ...

    def create_token_pair(self, user_id: uuid.UUID) -> TokenPairDTO: ...

    def decode_jwt(
        self,
        token: str | bytes,
        public_key: str | None = None,
        algorithm: str | None = None,
    ) -> dict[str, object]: ...

    def get_remaining_ttl_seconds(self, payload: dict[str, object]) -> int: ...

    def get_jwks(self) -> dict[str, object]: ...

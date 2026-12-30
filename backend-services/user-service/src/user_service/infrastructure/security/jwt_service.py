import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from jwt.algorithms import RSAAlgorithm

from user_service.application.errors import InvalidJWTKeyError, TokenDecodeError
from user_service.application.ports.security import TokenService
from user_service.application.usecases.users.dtos import TokenPairDTO
from user_service.config import Config


@lru_cache(maxsize=8)
def _read_key_text(path: Path) -> str:
    return path.read_text()


@lru_cache(maxsize=8)
def _build_public_jwk(public_key_pem: str) -> dict[str, object]:
    public_key = load_pem_public_key(public_key_pem.encode())
    if not isinstance(public_key, RSAPublicKey):
        raise InvalidJWTKeyError()
    return json.loads(RSAAlgorithm.to_jwk(public_key))


class JwtTokenService(TokenService):
    def __init__(self, config: Config) -> None:
        self.config = config

    def get_private_key(self) -> str:
        return _read_key_text(self.config.auth_jwt.PRIVATE_KEY)

    def get_public_key(self) -> str:
        return _read_key_text(self.config.auth_jwt.PUBLIC_KEY)

    def get_key_id(self) -> str:
        return hashlib.sha256(self.get_public_key().encode()).hexdigest()[:16]

    def get_public_jwk(self) -> dict[str, object]:
        jwk = dict(_build_public_jwk(self.get_public_key()))
        jwk.update(
            kid=self.get_key_id(),
            use="sig",
            alg=self.config.auth_jwt.ALGORITHM,
        )
        return jwk

    def get_jwks(self) -> dict[str, object]:
        return {"keys": [self.get_public_jwk()]}

    def encode_jwt(
        self,
        payload: dict[str, object],
        private_key: str | None = None,
        algorithm: str | None = None,
        expire_timedelta: timedelta | None = None,
        expire_minutes: int | None = None,
        token_type: str | None = None,
    ) -> str:
        private_key = private_key or self.get_private_key()
        algorithm = algorithm or self.config.auth_jwt.ALGORITHM
        to_encode = payload.copy()
        now = datetime.now(UTC)

        if expire_timedelta:
            expire = now + expire_timedelta
        elif expire_minutes:
            expire = now + timedelta(minutes=expire_minutes)
        else:
            expire = now + timedelta(
                minutes=self.config.auth_jwt.ACCESS_TOKEN_EXPIRE_MINUTES,
            )

        to_encode.update(
            exp=expire,
            iat=now,
        )
        if token_type is not None:
            to_encode["token_type"] = token_type
        encoded = jwt.encode(
            to_encode,
            private_key,
            algorithm=algorithm,
            headers={"kid": self.get_key_id()},
        )
        return encoded

    def decode_jwt(
        self,
        token: str | bytes,
        public_key: str | None = None,
        algorithm: str | None = None,
    ) -> dict[str, object]:
        public_key = public_key or self.get_public_key()
        algorithm = algorithm or self.config.auth_jwt.ALGORITHM
        try:
            decoded = jwt.decode(
                token,
                public_key,
                algorithms=[algorithm],
            )
        except jwt.InvalidTokenError as err:
            raise TokenDecodeError() from err
        return decoded

    def create_access_token(
        self,
        data: dict[str, object],
        expire_minutes: int | None = None,
        token_type: str = "access",
    ) -> str:
        expire_minutes = expire_minutes or self.config.auth_jwt.ACCESS_TOKEN_EXPIRE_MINUTES

        return self.encode_jwt(
            payload=data,
            expire_minutes=expire_minutes,
            token_type=token_type,
        )

    def create_refresh_token(self, data: dict[str, object]) -> str:
        return self.encode_jwt(
            payload=data,
            expire_timedelta=timedelta(
                days=self.config.auth_jwt.REFRESH_TOKEN_EXPIRE_DAYS,
            ),
            token_type="refresh",
        )

    def create_token_pair(self, user_id: uuid.UUID) -> TokenPairDTO:
        return TokenPairDTO(
            access_token=self.create_access_token({"sub": str(user_id)}),
            refresh_token=self.create_refresh_token({"sub": str(user_id)}),
        )

    @staticmethod
    def get_remaining_ttl_seconds(payload: dict[str, object]) -> int:
        exp = payload.get("exp")
        if not isinstance(exp, (int, float)):
            return 0
        remaining = int(exp - datetime.now(UTC).timestamp())
        return max(remaining, 0)

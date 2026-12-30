from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv

SERVICE_ROOT = Path(__file__).resolve().parents[1]

_env_file = SERVICE_ROOT / ".env"
if not _env_file.exists():
    _env_file = SERVICE_ROOT / ".env.example"
load_dotenv(_env_file)

from user_service.config import config
from user_service.infrastructure.security import BcryptPasswordHasher, JwtTokenService


@pytest.fixture(scope="session", autouse=True)
def jwt_keys(tmp_path_factory: pytest.TempPathFactory) -> None:
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()

    keys_dir = tmp_path_factory.mktemp("jwt")
    private_key_path = keys_dir / "jwt-private.pem"
    public_key_path = keys_dir / "jwt-public.pem"

    private_key_path.write_bytes(
        private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ),
    )
    public_key_path.write_bytes(
        public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
    )

    config.auth_jwt.PRIVATE_KEY = private_key_path
    config.auth_jwt.PUBLIC_KEY = public_key_path


@pytest.fixture
def jwt_utils():
    return JwtTokenService(config)


@pytest.fixture
def password_hasher():
    return BcryptPasswordHasher()

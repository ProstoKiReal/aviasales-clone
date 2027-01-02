from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from user_service.config.app import APPConfig
from user_service.config.auth_jwt import AuthJWT
from user_service.config.database import DatabaseConfig
from user_service.config.email import EmailConfig
from user_service.config.geocoding import GeocodingConfig
from user_service.config.observability import ObservabilityConfig
from user_service.config.otp import OTPConfig
from user_service.config.rabbitmq import RabbitMQConfig
from user_service.config.redis import RedisConfig
from user_service.config.s3 import S3Config


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database: DatabaseConfig = DatabaseConfig()
    auth_jwt: AuthJWT = AuthJWT()
    app: APPConfig = APPConfig()
    otp: OTPConfig = OTPConfig()
    rabbitmq: RabbitMQConfig = RabbitMQConfig()
    email: EmailConfig = EmailConfig()
    redis: RedisConfig = RedisConfig()
    s3: S3Config = S3Config()
    geocoding: GeocodingConfig = GeocodingConfig()
    observability: ObservabilityConfig = ObservabilityConfig()


@lru_cache(1)
def create_config() -> Config:
    return Config()


config = create_config()

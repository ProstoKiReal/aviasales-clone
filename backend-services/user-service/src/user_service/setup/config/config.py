from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from user_service.setup.config.app import APPConfig
from user_service.setup.config.auth_jwt import AuthJWT
from user_service.setup.config.database import DatabaseConfig
from user_service.setup.config.email import EmailConfig
from user_service.setup.config.otp import OTPConfig
from user_service.setup.config.rabbitmq import RabbitMQConfig
from user_service.setup.config.redis import RedisConfig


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


@lru_cache(1)
def create_config() -> Config:
    return Config()


config = create_config()

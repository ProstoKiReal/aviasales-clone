from urllib.parse import quote

from pydantic_settings import BaseSettings, SettingsConfigDict


class RabbitMQConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RABBITMQ_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    HOST: str
    PORT: int
    USER: str
    PASSWORD: str

    @property
    def URL(self) -> str:
        user = quote(self.USER, safe="")
        password = quote(self.PASSWORD, safe="")
        return f"amqp://{user}:{password}@{self.HOST}:{self.PORT}/"

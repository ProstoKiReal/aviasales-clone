from pydantic_settings import BaseSettings, SettingsConfigDict


class EmailConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="EMAIL_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TOKEN_TTL_MINUTES: int = 1440

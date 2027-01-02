from pydantic_settings import BaseSettings, SettingsConfigDict


class S3Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="S3_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENDPOINT: str
    PUBLIC_ENDPOINT: str | None
    ACCESS_KEY: str
    SECRET_KEY: str
    REGION: str
    PROFILES_BUCKET: str
    DOCUMENTS_BUCKET: str
    PRESIGNED_URL_TTL_SECONDS: int

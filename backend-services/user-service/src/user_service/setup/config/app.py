from pydantic_settings import BaseSettings, SettingsConfigDict


class APPConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    MODE: str
    NAME: str
    HOST: str
    PORT: int

    @property
    def is_prod(self) -> bool:
        return self.MODE == "prod"

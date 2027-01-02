from pydantic_settings import BaseSettings, SettingsConfigDict


class GeocodingConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GEOCODING_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    BASE_URL: str = "https://photon.komoot.io"
    TIMEOUT_SECONDS: float = 5.0
    USER_AGENT: str = "aviasales-clone/0.1"

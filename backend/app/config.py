from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TRACT_")

    cors_origin: str = "http://localhost:5173"


settings = Settings()

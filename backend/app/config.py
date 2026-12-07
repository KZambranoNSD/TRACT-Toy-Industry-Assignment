from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TRACT_")

    cors_origin: str = "http://localhost:5173"
    data_dir: Path = Path("../data")
    database_url: str = "sqlite:///./tract.db"


settings = Settings()

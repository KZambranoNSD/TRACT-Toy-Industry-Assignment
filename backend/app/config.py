from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TRACT_")

    cors_origin: str = "http://localhost:5173"
    data_dir: Path = Path("../data")
    database_url: str = "sqlite:///./tract.db"
    # Dev-only defaults: override TRACT_JWT_SECRET and TRACT_SEED_PASSWORD
    # anywhere other than a local machine.
    jwt_secret: str = "dev-only-insecure-jwt-secret-change-me"
    token_ttl_minutes: int = 60
    seed_password: str = "fairtoy-dev"


settings = Settings()

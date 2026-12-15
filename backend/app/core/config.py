from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./doublecheck.db"
    secret_key: str = ""
    token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    storage_dir: Path = Path("../storage")
    max_upload_mb: int = 100
    log_dir: Path = Path("logs")

    @field_validator("secret_key")
    @classmethod
    def _secret_obrigatoria(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError(
                "SECRET_KEY deve ter ao menos 32 caracteres. Veja o .env.example."
            )
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

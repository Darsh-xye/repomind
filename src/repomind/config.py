"""Settings, loaded from environment variables (prefix REPOMIND_) or a .env file.

Keeping all configuration in one typed object means every other module asks
`get_settings()` instead of reading os.environ directly.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="REPOMIND_", env_file=".env", extra="ignore")

    database_url: str = "postgresql://repomind:repomind@localhost:5432/repomind"
    redis_url: str = "redis://localhost:6379/0"


@lru_cache
def get_settings() -> Settings:
    return Settings()

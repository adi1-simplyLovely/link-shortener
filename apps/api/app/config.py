from pydantic_settings import BaseSettings, SettingsConfigDict
from enum import Enum
from typing import Optional

class Environment(str, Enum):
    development = "development"
    staging = "staging"
    production = "production"

import os

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "..", ".env"),
        extra="ignore"
    )
    
    # Required
    app_env: Environment
    port: int
    database_url: str
    api_key: str
    
    # Optional with defaults
    log_level: str = "info"
    cors_origin: str
    sensitive_headers: list[str] = ["authorization", "x-api-key"]
    redis_url: str = "redis://localhost:6379/0"

redis_url: str = "redis://localhost:6379"

settings = Settings()


"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://sfg:sfg@localhost:5432/sfg"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    # LLM
    agent_llm: str = "minimax/MiniMax-M2.5"
    report_llm: str = "minimax/MiniMax-M2.5"
    minimax_api_key: str = ""

    # Simulation defaults
    max_agents: int = 40
    max_rounds: int = 12
    silent_ratio: float = 0.15
    agent_temperature: float = 0.8
    agent_max_tokens: int = 400
    report_max_tokens: int = 4000
    report_temperature: float = 0.3

    # CORS
    cors_origins: list[str] = ["http://localhost", "http://localhost:3000", "http://localhost:8000"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()

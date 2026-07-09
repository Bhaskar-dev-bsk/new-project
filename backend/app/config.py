from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "SIGNVERSE"
    version: str = "1.0.0"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://signtalk:signtalk_secret@localhost:5432/signtalk"
    secret_key: str = "change-me-in-production"
    cors_origins: str = "http://localhost:3000"

    vision_service_url: str = "http://localhost:8001"
    recognition_service_url: str = "http://localhost:8002"
    llm_service_url: str = "http://localhost:8003"
    tts_service_url: str = "http://localhost:8004"
    translation_service_url: str = "http://localhost:8005"

    emergency_mode_enabled: bool = True
    offline_mode: bool = False
    prometheus_enabled: bool = True

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()

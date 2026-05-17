from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(
        default="postgresql+psycopg://neuro_apk:neuro_apk_password@postgres:5432/neuro_apk",
        alias="DATABASE_URL",
    )
    qdrant_url: str = Field(default="http://qdrant:6333", alias="QDRANT_URL")
    qdrant_collection: str = Field(default="neuro_apk_chunks", alias="QDRANT_COLLECTION")

    lm_studio_base_url: str = Field(default="http://host.docker.internal:1234/v1", alias="LM_STUDIO_BASE_URL")
    lm_studio_model: str = Field(default="qwen3.5-9b", alias="LM_STUDIO_MODEL")
    llm_temperature: float = Field(default=0.15, alias="LLM_TEMPERATURE")
    llm_timeout_seconds: float = Field(default=60, alias="LLM_TIMEOUT_SECONDS")

    crawler_start_url: str = Field(default="https://cctmcx.ru/", alias="CRAWLER_START_URL")
    crawler_max_pages: int = Field(default=80, alias="CRAWLER_MAX_PAGES")
    crawler_max_depth: int = Field(default=3, alias="CRAWLER_MAX_DEPTH")
    crawler_delay_seconds: float = Field(default=0.5, alias="CRAWLER_DELAY_SECONDS")

    cors_origins: str = Field(default="http://localhost:3000,http://127.0.0.1:3000", alias="CORS_ORIGINS")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def lm_candidate_base_urls(self) -> list[str]:
        configured = self.lm_studio_base_url.rstrip("/")
        candidates = [configured]
        if "host.docker.internal" in configured:
            candidates.append(configured.replace("host.docker.internal", "localhost"))
        elif "localhost" in configured:
            candidates.append(configured.replace("localhost", "host.docker.internal"))
        return list(dict.fromkeys(candidates))


@lru_cache
def get_settings() -> Settings:
    return Settings()

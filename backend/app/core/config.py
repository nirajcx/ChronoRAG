from functools import lru_cache
from urllib.parse import quote

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    local_user: str = "admin"
    local_password: SecretStr
    database_name: str = "chronorag"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    redis_host: str = "localhost"
    redis_port: int = 6379
    rabbitmq_host: str = "localhost"
    rabbitmq_port: int = 5672
    qdrant_url: str = "http://localhost:6333"
    minio_endpoint: str = "localhost:9000"
    documents_bucket: str = "documents"
    ollama_url: str = "http://localhost:11434"
    main_model: str = "qwen3:4b"
    embed_model: str = "bge-m3"
    context_window: int = Field(default=4096, gt=0)
    model_concurrency: int = Field(default=1, gt=0)
    model_timeout: float = Field(default=120, gt=0)
    model_keep_alive: str = "5m"
    worker_concurrency: int = Field(default=1, gt=0)
    task_retries: int = Field(default=3, ge=0)
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    api_url: str = "http://localhost:8000"

    def _url(self, scheme: str, host: str, port: int, path: str) -> str:
        user = quote(self.local_user, safe="")
        password = quote(self.local_password.get_secret_value(), safe="")
        return f"{scheme}://{user}:{password}@{host}:{port}/{path}"

    @property
    def database_url(self) -> str:
        return self._url(
            "postgresql+asyncpg",
            self.postgres_host,
            self.postgres_port,
            quote(self.database_name, safe=""),
        )

    @property
    def redis_url(self) -> str:
        return self._url("redis", self.redis_host, self.redis_port, "0")

    @property
    def broker_url(self) -> str:
        return self._url("amqp", self.rabbitmq_host, self.rabbitmq_port, "%2F")


@lru_cache
def settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]

from pydantic_settings import BaseSettings, SettingsConfigDict


class Registry(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    reranker: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    advanced_reranker: str = "BAAI/bge-reranker-v2-m3"

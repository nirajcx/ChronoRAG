from fastapi import FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.exceptions import install_handlers
from app.core.responses import ERROR_RESPONSES, Success
from app.middleware.request_id import request_id


class Registry(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    reranker: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    advanced_reranker: str = "BAAI/bge-reranker-v2-m3"


app = FastAPI(responses=ERROR_RESPONSES, title="ChronoRAG native model registry")

install_handlers(app)
app.middleware("http")(request_id)


@app.get("/registry")
def registry() -> Success[Registry]:
    return Success(data=Registry())

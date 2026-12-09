from contextlib import asynccontextmanager

import httpx
from chronorag_ai.providers.ollama import Ollama
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from miniopy_async.api import Minio
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import create_async_engine

from app.api.v1.router import api, health
from app.core.config import settings
from app.core.exceptions import unexpected
from app.core.logging import configure
from app.middleware.request_id import request_id
from app.services.connectivity import Services


def create_app() -> FastAPI:
    config = settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        configure()
        engine = create_async_engine(config.database_url, pool_pre_ping=True)
        redis = Redis.from_url(config.redis_url)
        storage = Minio(
            config.minio_endpoint,
            access_key=config.local_user,
            secret_key=config.local_password.get_secret_value(),
            secure=False,
            region="us-east-1",
        )
        async with httpx.AsyncClient(timeout=4, trust_env=False) as http, storage:
            application.state.services = Services(
                config, engine, redis, storage, http, Ollama(config, http)
            )
            try:
                yield
            finally:
                await redis.aclose()
                await engine.dispose()

    app = FastAPI(title="ChronoRAG", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET"],
        allow_headers=["*"],
    )
    app.middleware("http")(request_id)
    app.add_exception_handler(Exception, unexpected)
    app.include_router(health)
    app.include_router(api)
    return app


app = create_app()

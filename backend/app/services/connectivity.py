import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import aio_pika
import httpx
from miniopy_async.api import Minio
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.ollama import Ollama


class ServiceStatus(BaseModel):
    name: str
    required: bool
    available: bool


@dataclass
class Services:
    config: Settings
    session_factory: async_sessionmaker[AsyncSession]
    redis: Redis
    storage: Minio
    http: httpx.AsyncClient
    ollama: Ollama

    async def postgres(self):
        async with self.session_factory() as db:
            await db.execute(text("SELECT 1"))

    async def rabbit(self):
        conn = await aio_pika.connect(self.config.broker_url)
        await conn.close()

    async def qdrant(self):
        (await self.http.get(self.config.qdrant_url + "/readyz")).raise_for_status()

    async def bucket(self):
        if not await self.storage.bucket_exists(self.config.documents_bucket):
            raise LookupError("Documents bucket missing")

    async def cache(self):
        await self.redis.execute_command("PING")

    async def status(self) -> list[ServiceStatus]:
        async def probe(name: str, check: Callable[[], Awaitable], required: bool = True):
            try:
                async with asyncio.timeout(3):
                    await check()
                available = True
            except Exception:
                available = False
            return ServiceStatus(name=name, required=required, available=available)

        return list(
            await asyncio.gather(
                probe("PostgreSQL", self.postgres),
                probe("Redis", self.cache),
                probe("RabbitMQ", self.rabbit),
                probe("Qdrant", self.qdrant),
                probe("MinIO", self.bucket),
                probe("Ollama", self.ollama.models, False),
            )
        )

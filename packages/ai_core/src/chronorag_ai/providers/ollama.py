import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any, Protocol

import httpx
from chronorag_common.config import Settings


class ModelProvider(Protocol):
    async def models(self) -> list[str]: ...
    async def chat(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        schema: dict | None = None,
        tools: list[dict] | None = None,
    ) -> dict: ...
    def stream(self, messages: list[dict], *, model: str | None = None) -> AsyncIterator[str]: ...
    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]: ...


class Ollama:
    def __init__(self, settings: Settings, client: httpx.AsyncClient):
        self.config = settings
        self.client = client
        self.slots = asyncio.Semaphore(settings.model_concurrency)

    async def models(self) -> list[str]:
        response = await self.client.get(f"{self.config.ollama_url}/api/tags")
        response.raise_for_status()
        return [item["name"] for item in response.json()["models"]]

    def _payload(self, model: str) -> dict[str, Any]:
        return {
            "model": model,
            "keep_alive": self.config.model_keep_alive,
            "options": {"num_ctx": self.config.context_window},
        }

    async def _post(self, path: str, payload: dict) -> dict:
        async with self.slots:
            response = await self.client.post(
                self.config.ollama_url + path, json=payload, timeout=self.config.model_timeout
            )
            response.raise_for_status()
            return response.json()

    async def chat(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        schema: dict | None = None,
        tools: list[dict] | None = None,
    ) -> dict:
        payload = self._payload(model or self.config.main_model)
        if schema is not None:
            payload["format"] = schema
        if tools is not None:
            payload["tools"] = tools
        return (await self._post("/api/chat", dict(payload, messages=messages, stream=False)))[
            "message"
        ]

    async def stream(self, messages: list[dict], *, model: str | None = None) -> AsyncIterator[str]:
        payload = dict(
            self._payload(model or self.config.main_model), messages=messages, stream=True
        )
        async with (
            self.slots,
            self.client.stream(
                "POST",
                self.config.ollama_url + "/api/chat",
                json=payload,
                timeout=self.config.model_timeout,
            ) as response,
        ):
            response.raise_for_status()
            async for line in response.aiter_lines():
                chunk = json.loads(line)
                if "error" in chunk:
                    raise RuntimeError("Ollama interrupted generation")
                yield chunk["message"]["content"]

    async def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        payload = dict(self._payload(model or self.config.embed_model), input=texts)
        return (await self._post("/api/embed", payload))["embeddings"]

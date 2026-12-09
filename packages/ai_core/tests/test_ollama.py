import json

import httpx
from chronorag_ai.providers.ollama import Ollama
from chronorag_common.config import Settings
from pydantic import SecretStr


async def test_provider_requests():
    requests = []

    def handle(request: httpx.Request):
        requests.append(request)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "installed:4b"}]})
        payload = json.loads(request.content)
        if request.url.path == "/api/embed":
            return httpx.Response(200, json={"embeddings": [[0.25]]})
        if payload["stream"]:
            return httpx.Response(
                200, text='{"message":{"content":"one"}}\n{"message":{"content":" two"}}\n'
            )
        return httpx.Response(200, json={"message": {"content": "{}"}})

    config = Settings(
        local_password=SecretStr("fixture"), main_model="test:4b", embed_model="test:embed"
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        provider = Ollama(config, client)
        assert requests == []
        assert await provider.models() == ["installed:4b"]
        assert await provider.chat([], schema={"type": "object"}, tools=[]) == {"content": "{}"}
        body = json.loads(requests[-1].content)
        assert (
            body["model"] == "test:4b"
            and body["format"] == {"type": "object"}
            and body["tools"] == []
        )
        assert [chunk async for chunk in provider.stream([])] == ["one", " two"]
        assert await provider.embed(["word"]) == [[0.25]]
        assert json.loads(requests[-1].content)["model"] == "test:embed"

from unittest.mock import AsyncMock

import httpx
from app.api.dependencies import services
from app.main import app
from app.services.connectivity import ServiceStatus


async def test_readiness_and_model_discovery():
    runtime = AsyncMock()
    runtime.status.return_value = [
        ServiceStatus(name="PostgreSQL", available=True, required=True),
        ServiceStatus(name="Ollama", available=False, required=False),
    ]
    runtime.ollama.models.return_value = ["local:latest"]
    app.dependency_overrides[services] = lambda: runtime
    try:
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://test") as client,
        ):
            assert (await client.get("/health/live")).headers["x-request-id"]
            assert (await client.get("/health/ready")).status_code == 200
            runtime.status.return_value[0].available = False
            assert (await client.get("/health/ready")).status_code == 503
            assert (await client.get("/api/v1/system/status")).json()[0]["available"] is False
            assert (await client.get("/api/v1/models")).json() == {"models": ["local:latest"]}
            assert (await client.get("/api/v1/system/version")).json()["version"] == "0.1.0"
    finally:
        app.dependency_overrides.clear()

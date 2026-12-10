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
            assert (await client.get("/api/v1/system/status")).json()["data"][0][
                "available"
            ] is False
            assert (await client.get("/api/v1/models")).json()["data"] == {
                "models": ["local:latest"]
            }
            assert (await client.get("/api/v1/system/version")).json()["data"]["version"] == "0.1.0"
    finally:
        app.dependency_overrides.clear()


async def test_global_error_contract_and_openapi():
    from app.main import create_app

    application = create_app()

    @application.get("/test-failure", include_in_schema=False)
    async def broken():
        raise RuntimeError("private diagnostic")

    async with (
        application.router.lifespan_context(application),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(application),
            base_url="http://test",
            headers={"Origin": "http://localhost:3000"},
        ) as client,
    ):
        assert (await client.get("/health/live")).json() == {
            "ok": True,
            "data": {"status": "alive"},
        }
        for response, status, code in [
            (await client.get("/missing"), 404, "not_found"),
            (await client.post("/health/live"), 405, "method_not_allowed"),
            (await client.get("/api/v1/auth/me"), 401, "unauthorized"),
            (
                await client.post("/api/v1/auth/login", json={"password": "private diagnostic"}),
                422,
                "validation_error",
            ),
            (await client.get("/test-failure"), 500, "internal_server_error"),
        ]:
            body = response.json()
            assert response.status_code == status and body["ok"] is False
            assert body["error"]["code"] == code
            assert body["request_id"] == response.headers["x-request-id"]
            assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
            assert "private diagnostic" not in response.text
            if status == 405:
                assert "GET" in response.headers["allow"]
            if status == 422:
                assert body["error"]["fields"][0]["field"] == "body.username"
        schema = (await client.get("/openapi.json")).json()
        login = schema["paths"]["/api/v1/auth/login"]["post"]["responses"]
        assert login["422"]["content"]["application/json"]["schema"]["$ref"].endswith("/Failure")

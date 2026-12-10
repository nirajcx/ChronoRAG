"""Smoke-test the running backend, MCP transport, broker and result store."""

import asyncio

import httpx
from app.worker import ping_task
from chronorag_mcp.config import Config
from fastmcp import Client


async def main():
    config = Config()
    async with httpx.AsyncClient(base_url=config.api_url) as http:
        for path in (
            "/health/live",
            "/health/ready",
            "/api/v1/system/version",
            "/api/v1/system/status",
        ):
            response = await http.get(path)
            print(path, response.status_code, response.json(), flush=True)
            response.raise_for_status()
            assert response.json()["ok"] is True and "data" in response.json()
        models = await http.get("/api/v1/models")
        print("/api/v1/models", models.status_code, models.json())
        assert models.status_code in (200, 503)
        assert models.json()["ok"] == (models.status_code == 200)
    async with Client(f"http://{config.mcp_host}:{config.mcp_port}{config.mcp_path}") as client:
        print("MCP tools", [tool.name for tool in await client.list_tools()])
        assert (await client.call_tool("ping", {})).data == "pong"
        assert (await client.call_tool("calculate_percentage", {"part": 3, "total": 4})).data == 75
        result = await client.call_tool("get_system_status", {})
        assert any(
            service["name"] == "PostgreSQL" and service["available"] for service in result.data
        )
    assert ping_task.delay().get(timeout=15) == "pong"
    print("Celery returned pong via RabbitMQ and Redis")


if __name__ == "__main__":
    asyncio.run(main())

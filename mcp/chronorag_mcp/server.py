import httpx
from fastmcp import FastMCP

from chronorag_mcp.config import Config
from chronorag_mcp.tools.analytics import calculate_percentage

config = Config()
server = FastMCP("ChronoRAG")
server.tool(calculate_percentage)


@server.tool
def ping() -> str:
    """Check the MCP request path."""
    return "pong"


@server.tool
async def get_system_status() -> list[dict]:
    """Probe local dependencies through the backend status API."""
    async with httpx.AsyncClient(timeout=6, trust_env=False) as client:
        response = await client.get(config.api_url + "/api/v1/system/status")
        response.raise_for_status()
        return response.json()["data"]


if __name__ == "__main__":
    server.run(
        transport="streamable-http",
        show_banner=False,
        host=config.mcp_host,
        port=config.mcp_port,
        path=config.mcp_path,
    )

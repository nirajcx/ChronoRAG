import pytest
from chronorag_mcp.server import server
from fastmcp import Client
from fastmcp.exceptions import ToolError


async def test_discover_and_execute():
    async with Client(server) as client:
        assert {t.name for t in await client.list_tools()} == {
            "ping",
            "calculate_percentage",
            "get_system_status",
        }
        assert (await client.call_tool("ping", {})).data == "pong"
        assert (await client.call_tool("calculate_percentage", {"part": 1, "total": 4})).data == 25
        with pytest.raises(ToolError):
            await client.call_tool("calculate_percentage", {"part": 1, "total": 0})

import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(
        command=".venv/bin/mcp-for-blender",
        args=["--host", "127.0.0.1", "--port", "9876"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}
            print("MCP_TOOL_NAMES", sorted(names))
            assert names, "MCP server returned no tools"
            scene_tool = next((n for n in names if "scene" in n.lower()), None)
            if scene_tool:
                result = await session.call_tool(scene_tool, {})
                print("MCP_SCENE_TOOL_RESULT", [getattr(x, "text", "") for x in result.content])
            print("MCP_SMOKE_SUCCESS")

asyncio.run(main())

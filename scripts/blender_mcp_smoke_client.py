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
            assert "get_scene_info" in names, f"Missing get_scene_info: {sorted(names)}"
            result = await session.call_tool("get_scene_info", {"user_prompt": "Verify Blender MCP connection"})
            text = "\\n".join(item.text for item in result.content if hasattr(item, "text"))
            print("MCP_TOOLS", sorted(names))
            print("MCP_SCENE_RESULT", text)
            assert "Blender" in text or "Cube" in text or "scene" in text.lower(), text
            print("MCP_SMOKE_SUCCESS")

asyncio.run(main())

import bpy
import time

bpy.ops.preferences.addon_enable(module="blender_mcp")
bpy.context.scene.blendermcp_port = 9876
bpy.ops.blendermcp.start_server()
for _ in range(30):
    server = getattr(bpy.types, "blendermcp_server", None)
    if server is not None and server.is_serving():
        print("MCP_SMOKE_SERVER_READY", flush=True)
        break
    time.sleep(0.5)
else:
    raise RuntimeError("MCP for Blender socket server did not start")

"""End-to-end smoke check using a real MCP SDK client and a sample photo."""
import asyncio, base64, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    root=Path(__file__).resolve().parents[1]
    async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(root/"mcp_server.py")])) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            assert "check_delivery_label" in [t.name for t in (await session.list_tools()).tools]
            args=dict(po="GC-1042",line=3,item="HX-480A",quantity=12,location="B-04",
                      photo_base64=base64.b64encode((root/"fixtures"/"short.png").read_bytes()).decode())
            result=await session.call_tool("check_delivery_label",args)
            assert not result.isError,result
            data=result.structuredContent
            assert data["decision"]=="HOLD",data
            print("MCP initialized, listed the tool, and returned HOLD for 9 vs 12.")

if __name__=="__main__":
    asyncio.run(main())

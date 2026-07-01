"""MCP server that exposes the gateway as a single MCP interface."""

from __future__ import annotations

import logging
from typing import Any

import mcp.types as types
from mcp.server import FastMCP

from mcp_gateway.config import GatewayConfig, load_config
from mcp_gateway.gateway import Gateway

logger = logging.getLogger(__name__)


def create_mcp_server(config: GatewayConfig) -> FastMCP:
    """Create a FastMCP server that wraps the gateway."""
    mcp_server = FastMCP(
        name="mcp-gateway",
        version="0.1.0",
        instructions="Unified MCP gateway — aggregate multiple MCP servers into one interface.",
    )

    gateway = Gateway(config)

    # ---- Discovery tools ----

    @mcp_server.tool()
    async def list_servers() -> list[dict[str, Any]]:
        """List all connected MCP servers with their tool counts."""
        servers = []
        for name, conn in gateway.connections.items():
            servers.append(
                {
                    "name": name,
                    "description": conn.config.description,
                    "transport": conn.config.transport,
                    "tool_count": len(conn.tools),
                    "resource_count": len(conn.resources),
                }
            )
        return servers

    @mcp_server.tool()
    async def list_tools() -> list[dict[str, Any]]:
        """List all tools from all connected servers."""
        return gateway.all_tools

    @mcp_server.tool()
    async def list_resources() -> list[dict[str, Any]]:
        """List all resources from all connected servers."""
        return gateway.all_resources

    # ---- Tool call tool ----

    @mcp_server.tool()
    async def call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Call a tool on the server that provides it."""
        try:
            result = await gateway.call_tool(name, arguments or {})
            # Convert result to serializable dict
            output = []
            if hasattr(result, "content"):
                for content in result.content:
                    if isinstance(content, types.TextContent):
                        output.append({"type": "text", "text": content.text})
                    elif isinstance(content, types.ImageContent):
                        output.append(
                            {
                                "type": "image",
                                "data": content.data,
                                "mimeType": content.mimeType,
                            }
                        )
                    else:
                        output.append({"type": "other", "data": str(content)})
            return {
                "content": output,
                "isError": getattr(result, "isError", False),
            }
        except Exception as e:
            logger.exception("Error calling tool %s", name)
            return {
                "content": [{"type": "text", "text": f"Error: {e}"}],
                "isError": True,
            }

    # ---- Server management ----

    @mcp_server.tool()
    async def server_status() -> dict[str, Any]:
        """Get status of all connected servers."""
        return {
            "connected": gateway.get_server_names(),
            "tool_counts": gateway.get_server_tool_count(),
            "total_tools": sum(gateway.get_server_tool_count().values()),
        }

    return mcp_server


async def run_gateway_server(config_path: str | None = None) -> None:
    """Run the MCP gateway server."""
    if config_path:
        config = load_config(config_path)
    else:
        from mcp_gateway.config import parse_config
        import yaml

        # Default: try config.yaml in current dir
        import os

        default_path = os.path.join(os.getcwd(), "config.yaml")
        if os.path.exists(default_path):
            with open(default_path) as f:
                data = yaml.safe_load(f)
            config = parse_config(data)
        else:
            raise FileNotFoundError(
                "No config found. Provide --config or create config.yaml in the current directory."
            )

    mcp_server = create_mcp_server(config)
    logger.info("Starting MCP gateway server with %d servers configured", len(config.servers))
    mcp_server.run(transport="stdio")

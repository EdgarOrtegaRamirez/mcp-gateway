"""Core gateway engine — connects to multiple MCP servers and aggregates tools."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import mcp
import mcp.client.stdio
import mcp.types as types

from mcp_gateway.config import GatewayConfig, ServerConfig

logger = logging.getLogger(__name__)


@dataclass
class ServerConnection:
    """A single connected MCP server."""

    config: ServerConfig
    session: mcp.ClientSession | None = None
    read_stream: Any = None
    write_stream: Any = None
    initialized: bool = False
    tools: list[types.Tool] = field(default_factory=list)
    resources: list[types.Resource] = field(default_factory=list)


class Gateway:
    """Unified MCP gateway that aggregates multiple MCP servers."""

    def __init__(self, config: GatewayConfig):
        self.config = config
        self.connections: dict[str, ServerConnection] = {}

    # ---- Lifecycle ----

    async def start(self) -> list[str]:
        """Start all enabled servers. Returns list of connected server names."""
        started = []
        for server_cfg in self.config.servers:
            if not server_cfg.enabled:
                logger.info("Skipping disabled server: %s", server_cfg.name)
                continue
            try:
                conn = await self._connect_server(server_cfg)
                self.connections[server_cfg.name] = conn
                started.append(server_cfg.name)
                logger.info(
                    "Connected to %s: %d tools, %d resources",
                    server_cfg.name,
                    len(conn.tools),
                    len(conn.resources),
                )
            except Exception:
                logger.exception("Failed to connect to server: %s", server_cfg.name)

        if not started:
            raise RuntimeError("No servers connected successfully")
        return started

    async def stop(self) -> None:
        """Stop all server connections."""
        for name, conn in self.connections.items():
            try:
                if conn.read_stream is not None and conn.write_stream is not None:
                    await conn.read_stream.aclose()
                    await conn.write_stream.aclose()
            except Exception:
                logger.exception("Error closing connection to %s", name)
        self.connections.clear()

    # ---- Internal ----

    async def _connect_server(self, server_cfg: ServerConfig) -> ServerConnection:
        """Connect to a single MCP server via stdio."""
        conn = ServerConnection(config=server_cfg)
        params = mcp.client.stdio.StdioServerParameters(
            command=server_cfg.command or "",
            args=server_cfg.args or [],
            env={**server_cfg.env} if server_cfg.env else None,
        )

        async with mcp.client.stdio.stdio_client(params) as (read_stream, write_stream):
            conn.read_stream = read_stream
            conn.write_stream = write_stream
            session = mcp.ClientSession(
                read_stream,
                write_stream,
                client_info=types.Implementation(name="mcp-gateway", version="0.1.0"),
            )
            conn.session = session

            # Initialize the MCP session
            await session.initialize()
            conn.initialized = True

            # Fetch available tools and resources
            tools_resp = await session.list_tools()
            conn.tools = list(tools_resp.tools)

            resources_resp = await session.list_resources()
            conn.resources = list(resources_resp.resources)

        return conn

    # ---- Tool dispatch ----

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> types.CallToolResult:
        """Call a tool by name — dispatches to the right server."""
        target_server = None
        for conn in self.connections.values():
            for tool in conn.tools:
                if tool.name == name:
                    target_server = conn
                    break
            if target_server:
                break

        if not target_server:
            available = [t.name for c in self.connections.values() for t in c.tools]
            raise ValueError(f"Tool '{name}' not found. Available: {available}")

        if target_server.session is None:
            raise RuntimeError(f"Session for server '{target_server.config.name}' is not available")

        result = await target_server.session.call_tool(
            types.CallToolRequest(
                params=types.CallToolRequestParams(
                    name=name,
                    arguments=arguments,
                )
            )
        )
        return result

    # ---- Discovery ----

    @property
    def all_tools(self) -> list[dict[str, Any]]:
        """List all tools from all connected servers with source metadata."""
        tools = []
        for name, conn in self.connections.items():
            for tool in conn.tools:
                tool_dict = {
                    "name": tool.name,
                    "description": tool.description or "",
                    "inputSchema": tool.inputSchema if hasattr(tool, "inputSchema") else {},
                    "source_server": name,
                }
                tools.append(tool_dict)
        return tools

    @property
    def all_resources(self) -> list[dict[str, Any]]:
        """List all resources from all connected servers."""
        resources = []
        for name, conn in self.connections.items():
            for resource in conn.resources:
                resources.append(
                    {
                        "name": resource.name,
                        "uri": resource.uri,
                        "description": resource.description or "",
                        "source_server": name,
                    }
                )
        return resources

    def get_server_names(self) -> list[str]:
        """Get names of all connected servers."""
        return list(self.connections.keys())

    def get_server_tool_count(self) -> dict[str, int]:
        """Get tool count per connected server."""
        return {name: len(conn.tools) for name, conn in self.connections.items()}

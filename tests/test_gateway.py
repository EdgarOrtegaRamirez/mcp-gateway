"""Tests for MCP Gateway core engine."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from mcp_gateway.config import GatewayConfig, ServerConfig
from mcp_gateway.gateway import Gateway


class TestGatewayInit:
    """Tests for Gateway initialization."""

    def test_empty_config(self):
        config = GatewayConfig()
        gateway = Gateway(config)
        assert gateway.connections == {}

    def test_config_with_servers(self):
        config = GatewayConfig(
            servers=[
                ServerConfig(name="server1"),
                ServerConfig(name="server2"),
            ]
        )
        gateway = Gateway(config)
        assert gateway.config == config


class TestGatewayProperties:
    """Tests for Gateway property methods."""

    def test_all_tools_empty(self):
        gateway = Gateway(GatewayConfig())
        assert gateway.all_tools == []

    def test_all_tools_with_mock_data(self):
        config = GatewayConfig(
            servers=[ServerConfig(name="test")]
        )
        gateway = Gateway(config)

        # Mock a connection with tools
        mock_tool = MagicMock()
        mock_tool.name = "test_tool"
        mock_tool.description = "A test tool"
        mock_tool.inputSchema = {"type": "object"}

        mock_conn = MagicMock()
        mock_conn.tools = [mock_tool]
        mock_conn.config.name = "test"
        gateway.connections["test"] = mock_conn

        tools = gateway.all_tools
        assert len(tools) == 1
        assert tools[0]["name"] == "test_tool"
        assert tools[0]["source_server"] == "test"

    def test_all_resources_empty(self):
        gateway = Gateway(GatewayConfig())
        assert gateway.all_resources == []

    def test_get_server_names_empty(self):
        gateway = Gateway(GatewayConfig())
        assert gateway.get_server_names() == []

    def test_get_server_tool_count_empty(self):
        gateway = Gateway(GatewayConfig())
        assert gateway.get_server_tool_count() == {}


class TestGatewayCallTool:
    """Tests for tool dispatch."""

    @pytest.mark.asyncio
    async def test_call_tool_not_found(self):
        gateway = Gateway(GatewayConfig())
        with pytest.raises(ValueError, match="not found"):
            await gateway.call_tool("nonexistent", {})

    @pytest.mark.asyncio
    async def test_call_tool_dispatches_correctly(self):
        config = GatewayConfig(
            servers=[
                ServerConfig(name="server1"),
                ServerConfig(name="server2"),
            ]
        )
        gateway = Gateway(config)

        # Mock connections with tools
        mock_tool1 = MagicMock()
        mock_tool1.name = "tool_a"

        mock_tool2 = MagicMock()
        mock_tool2.name = "tool_b"

        mock_conn1 = MagicMock()
        mock_conn1.tools = [mock_tool1]
        mock_conn1.config.name = "server1"
        mock_conn1.session = AsyncMock()
        mock_conn1.session.call_tool = AsyncMock(
            return_value=MagicMock(content=[], isError=False)
        )

        mock_conn2 = MagicMock()
        mock_conn2.tools = [mock_tool2]
        mock_conn2.config.name = "server2"
        mock_conn2.session = AsyncMock()
        mock_conn2.session.call_tool = AsyncMock(
            return_value=MagicMock(content=[], isError=False)
        )

        gateway.connections["server1"] = mock_conn1
        gateway.connections["server2"] = mock_conn2

        # Call tool_b should go to server2
        result = await gateway.call_tool("tool_b", {})
        mock_conn2.session.call_tool.assert_called_once()
        assert result.content == []


class TestGatewayStop:
    """Tests for gateway shutdown."""

    @pytest.mark.asyncio
    async def test_stop_clears_connections(self):
        gateway = Gateway(GatewayConfig())
        mock_conn = MagicMock()
        mock_conn.read_stream = AsyncMock()
        mock_conn.read_stream.aclose = AsyncMock()
        mock_conn.write_stream = AsyncMock()
        mock_conn.write_stream.aclose = AsyncMock()
        gateway.connections["test"] = mock_conn

        await gateway.stop()
        assert gateway.connections == {}

    @pytest.mark.asyncio
    async def test_stop_empty(self):
        gateway = Gateway(GatewayConfig())
        await gateway.stop()  # Should not raise

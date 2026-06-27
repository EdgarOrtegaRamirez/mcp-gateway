"""Tests for MCP Gateway configuration."""

import pytest
import tempfile
import yaml
from pathlib import Path

from mcp_gateway.config import (
    GatewayConfig,
    ServerConfig,
    load_config,
    parse_config,
    save_config,
    sample_config,
)


class TestServerConfig:
    """Tests for ServerConfig dataclass."""

    def test_default_values(self):
        config = ServerConfig(name="test")
        assert config.name == "test"
        assert config.command is None
        assert config.args == []
        assert config.url is None
        assert config.env == {}
        assert config.transport == "stdio"
        assert config.enabled is True
        assert config.description == ""

    def test_custom_values(self):
        config = ServerConfig(
            name="postgres",
            command="npx",
            args=["-y", "postgres-mcp"],
            transport="sse",
            url="http://localhost:8081",
            enabled=False,
            description="PostgreSQL MCP server",
        )
        assert config.name == "postgres"
        assert config.transport == "sse"
        assert config.url == "http://localhost:8081"
        assert config.enabled is False


class TestGatewayConfig:
    """Tests for GatewayConfig dataclass."""

    def test_default_values(self):
        config = GatewayConfig()
        assert config.servers == []
        assert config.default_transport == "stdio"
        assert config.tool_prefix == ""
        assert config.max_concurrent == 10
        assert config.timeout == 30.0

    def test_with_servers(self):
        config = GatewayConfig(
            servers=[ServerConfig(name="gh"), ServerConfig(name="fs")],
            max_concurrent=5,
        )
        assert len(config.servers) == 2
        assert config.max_concurrent == 5


class TestParseConfig:
    """Tests for config parsing."""

    def test_parse_empty(self):
        config = parse_config({})
        assert config.servers == []

    def test_parse_single_server(self):
        data = {
            "servers": [
                {
                    "name": "test",
                    "command": "echo",
                    "args": ["hello"],
                    "enabled": True,
                }
            ]
        }
        config = parse_config(data)
        assert len(config.servers) == 1
        assert config.servers[0].name == "test"
        assert config.servers[0].command == "echo"
        assert config.servers[0].args == ["hello"]

    def test_parse_full_config(self):
        data = {
            "default_transport": "sse",
            "tool_prefix": "myorg_",
            "max_concurrent": 20,
            "timeout": 60.0,
            "servers": [
                {
                    "name": "db",
                    "url": "http://localhost:8081",
                    "transport": "sse",
                    "env": {"API_KEY": "secret"},
                    "description": "Database server",
                }
            ],
        }
        config = parse_config(data)
        assert config.default_transport == "sse"
        assert config.tool_prefix == "myorg_"
        assert config.max_concurrent == 20
        assert config.timeout == 60.0
        assert config.servers[0].url == "http://localhost:8081"
        assert config.servers[0].env == {"API_KEY": "secret"}

    def test_parse_disabled_server(self):
        data = {
            "servers": [
                {"name": "disabled", "enabled": False},
                {"name": "enabled", "enabled": True},
            ]
        }
        config = parse_config(data)
        assert config.servers[0].enabled is False
        assert config.servers[1].enabled is True


class TestSaveLoadConfig:
    """Tests for config file I/O."""

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = GatewayConfig(
                servers=[
                    ServerConfig(name="test", command="npx", args=["-y", "test-mcp"]),
                ],
                max_concurrent=5,
                tool_prefix="gw_",
            )
            path = Path(tmpdir) / "config.yaml"
            save_config(config, path)

            loaded = load_config(path)
            assert len(loaded.servers) == 1
            assert loaded.servers[0].name == "test"
            assert loaded.max_concurrent == 5
            assert loaded.tool_prefix == "gw_"

    def test_load_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/config.yaml")


class TestSampleConfig:
    """Tests for sample config generation."""

    def test_sample_config_is_valid_yaml(self):
        config_text = sample_config()
        data = yaml.safe_load(config_text)
        assert "servers" in data
        assert len(data["servers"]) >= 3

"""Gateway configuration management.

Supports YAML config files with multiple server definitions.
"""

from __future__ import annotations

import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ServerConfig:
    """Configuration for a single MCP server."""

    name: str
    command: str | None = None
    args: list[str] = field(default_factory=list)
    url: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    transport: str = "stdio"  # "stdio" or "sse"
    enabled: bool = True
    description: str = ""


@dataclass
class GatewayConfig:
    """Full gateway configuration."""

    servers: list[ServerConfig] = field(default_factory=list)
    default_transport: str = "stdio"
    tool_prefix: str = ""  # prefix for tool names to avoid collisions
    max_concurrent: int = 10
    timeout: float = 30.0


def load_config(path: str | Path) -> GatewayConfig:
    """Load gateway configuration from a YAML file."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r") as f:
        data = yaml.safe_load(f)

    return parse_config(data)


def parse_config(data: dict[str, Any]) -> GatewayConfig:
    """Parse raw config dict into GatewayConfig."""
    servers = []
    for srv in data.get("servers", []):
        servers.append(
            ServerConfig(
                name=srv["name"],
                command=srv.get("command"),
                args=srv.get("args", []),
                url=srv.get("url"),
                env=srv.get("env", {}),
                transport=srv.get("transport", "stdio"),
                enabled=srv.get("enabled", True),
                description=srv.get("description", ""),
            )
        )

    return GatewayConfig(
        servers=servers,
        default_transport=data.get("default_transport", "stdio"),
        tool_prefix=data.get("tool_prefix", ""),
        max_concurrent=data.get("max_concurrent", 10),
        timeout=data.get("timeout", 30.0),
    )


def save_config(config: GatewayConfig, path: str | Path) -> None:
    """Save gateway configuration to a YAML file."""
    config_path = Path(path)
    config_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "default_transport": config.default_transport,
        "tool_prefix": config.tool_prefix,
        "max_concurrent": config.max_concurrent,
        "timeout": config.timeout,
        "servers": [
            {
                "name": s.name,
                "command": s.command,
                "args": s.args,
                "url": s.url,
                "env": s.env,
                "transport": s.transport,
                "enabled": s.enabled,
                "description": s.description,
            }
            for s in config.servers
        ],
    }

    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def sample_config() -> str:
    """Return a sample configuration YAML."""
    return """# MCP Gateway Configuration
# Aggregates multiple MCP servers into one unified interface

default_transport: stdio
tool_prefix: ""  # e.g., "myorg_" to prefix all tool names
max_concurrent: 10
timeout: 30.0

servers:
  - name: github
    command: npx
    args: ["-y", "@modelcontextprotocol/server-github"]
    transport: stdio
    enabled: true
    description: "GitHub integration — repos, issues, PRs"

  - name: filesystem
    command: npx
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/user/projects"]
    transport: stdio
    enabled: true
    description: "Filesystem access for reading/writing files"

  - name: postgres
    url: "http://localhost:8081"
    transport: sse
    enabled: true
    description: "PostgreSQL database queries via SSE server"
"""

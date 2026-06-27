# MCP Gateway

Unified multi-server MCP gateway — aggregate multiple MCP servers into one interface.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-37_passed-brightgreen.svg)](tests/)

## What it does

MCP Gateway connects to multiple MCP (Model Context Protocol) servers and presents them as a single unified interface. Your AI coding agent connects to one endpoint and gets access to all tools and resources from all configured servers.

## Architecture

```
┌─────────────────────────────────────────┐
│          Your AI Agent                  │
│     (Cursor, Claude, W&B, etc.)         │
└────────────────┬────────────────────────┘
                 │ MCP Protocol (stdio/SSE)
                 ▼
┌─────────────────────────────────────────┐
│         MCP Gateway                     │
│                                         │
│  ┌──────────┐  ┌──────────┐  ┌────────┐│
│  │ Tool A   │  │ Tool B   │  │ Tool C ││  ← All tools unified
│  │ (GitHub) │  │ (FS)     │  │ (DB)   ││
│  └──────────┘  └──────────┘  └────────┘│
│                                         │
│  ┌──────────┐  ┌──────────┐             │
│  │ Server A │  │ Server B │  ...        │
│  └──────────┘  └──────────┘             │
└────────────────┬────────────────────────┘
                 │ stdio / SSE
    ┌────────────┼────────────┐
    ▼            ▼            ▼
  GitHub      Filesystem   PostgreSQL
  MCP Server  MCP Server   MCP Server
```

## Quick Start

```bash
# Install
pip install mcp-gateway

# Generate sample config
mcp-gateway sample-config > config.yaml

# Edit config.yaml to add your servers

# Start the unified MCP server
mcp-gateway start

# List connected servers
mcp-gateway list-servers --config config.yaml

# List all available tools
mcp-gateway list-tools --config config.yaml

# Call a specific tool
mcp-gateway call --config config.yaml \
    --name "github-search-repos" \
    --args '{"query":"mcp"}'
```

## Configuration

```yaml
# config.yaml
default_transport: stdio
tool_prefix: ""           # Prefix for tool names to avoid collisions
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
```

## CLI Reference

```
mcp-gateway <command> [options]

Commands:
  start           Start the MCP gateway server
  list-servers    List all connected servers and their tool counts
  list-tools      List all available tools with descriptions
  call            Call a specific tool on its source server
  sample-config   Print a sample configuration to stdout
```

### start

```
mcp-gateway start [--config CONFIG] [--transport TRANSPORT]
```

- `--config, -c`: Path to YAML config (default: `config.yaml`)
- `--transport, -t`: Transport: `stdio`, `sse`, or `streamable-http` (default: `stdio`)

### call

```
mcp-gateway call --config CONFIG --name TOOL_NAME [--args JSON]
```

- `--name, -n`: Tool name to call (required)
- `--args, -a`: JSON arguments (default: `{}`)

## Features

- **Multi-server aggregation**: Connect to any number of MCP servers
- **Unified tool interface**: All tools appear in one place
- **Standard transport**: Supports stdio (default) and SSE transports
- **YAML configuration**: Easy server management with config files
- **Discovery tools**: `list-servers`, `list-tools` for introspection
- **Cross-server tool calls**: Route tool calls to the correct server
- **Connection management**: Start, monitor, and gracefully stop all servers

## Install from Source

```bash
git clone https://github.com/EdgarOrtegaRamirez/mcp-gateway.git
cd mcp-gateway
pip install -e .
# For development:
pip install -e ".[dev]"
```

## Testing

```bash
pip install pytest pytest-asyncio
pytest tests/ -v
```

37 tests covering config parsing, gateway engine, CLI commands, and tool dispatch.

## License

MIT

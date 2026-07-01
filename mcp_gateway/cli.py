"""CLI entry point for MCP Gateway."""

from __future__ import annotations

import argparse
import json
import sys

from mcp_gateway.config import load_config, sample_config
from mcp_gateway.gateway import Gateway


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="mcp-gateway",
        description="Unified multi-server MCP gateway — aggregate multiple MCP servers into one interface.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  mcp-gateway start --config config.yaml
  mcp-gateway list-servers --config config.yaml
  mcp-gateway list-tools --config config.yaml
  mcp-gateway call --config config.yaml --name "github-search" --args '{"query":"hello"}'
  mcp-gateway sample-config > config.yaml
""",
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # start subcommand
    start_parser = subparsers.add_parser("start", help="Start the MCP gateway server")
    start_parser.add_argument(
        "--config",
        "-c",
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)",
    )
    start_parser.add_argument(
        "--transport",
        "-t",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="Transport to use (default: stdio)",
    )

    # list-servers subcommand
    list_srv_parser = subparsers.add_parser("list-servers", help="List all connected servers")
    list_srv_parser.add_argument("--config", "-c", default="config.yaml")

    # list-tools subcommand
    list_tools_parser = subparsers.add_parser("list-tools", help="List all available tools")
    list_tools_parser.add_argument("--config", "-c", default="config.yaml")

    # call subcommand
    call_parser = subparsers.add_parser("call", help="Call a tool")
    call_parser.add_argument("--config", "-c", default="config.yaml")
    call_parser.add_argument("--name", "-n", required=True, help="Tool name to call")
    call_parser.add_argument(
        "--args",
        "-a",
        default="{}",
        help="JSON string of arguments (default: {})",
    )

    # sample-config subcommand
    subparsers.add_parser("sample-config", help="Print sample config to stdout")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 1

    if args.command == "start":
        return cmd_start(args)
    elif args.command == "list-servers":
        return cmd_list_servers(args)
    elif args.command == "list-tools":
        return cmd_list_tools(args)
    elif args.command == "call":
        return cmd_call(args)
    elif args.command == "sample-config":
        return cmd_sample_config(args)

    return 0


def cmd_start(args: argparse.Namespace) -> int:
    """Start the MCP gateway server."""
    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    from mcp_gateway.server import create_mcp_server

    mcp_server = create_mcp_server(config)
    mcp_server.run(transport=args.transport)
    return 0


async def _run_gateway(config_path: str):
    """Helper to start gateway and return it."""
    config = load_config(config_path)
    gateway = Gateway(config)
    await gateway.start()
    return gateway


def cmd_list_servers(args: argparse.Namespace) -> int:
    """List all connected servers."""
    import asyncio

    async def _list():
        gateway = await _run_gateway(args.config)
        for name in gateway.get_server_names():
            conn = gateway.connections[name]
            count = len(conn.tools)
            print(f"  {name}: {count} tools")
        await gateway.stop()

    asyncio.run(_list())
    return 0


def cmd_list_tools(args: argparse.Namespace) -> int:
    """List all available tools."""
    import asyncio

    async def _list():
        gateway = await _run_gateway(args.config)
        for tool in gateway.all_tools:
            server = tool.get("source_server", "?")
            print(f"  [{server}] {tool['name']}: {tool['description'][:80]}")
        await gateway.stop()

    asyncio.run(_list())
    return 0


def cmd_call(args: argparse.Namespace) -> int:
    """Call a tool."""
    import asyncio

    async def _call():
        gateway = await _run_gateway(args.config)
        try:
            arguments = json.loads(args.args)
        except json.JSONDecodeError as e:
            print(f"Error parsing --args: {e}", file=sys.stderr)
            await gateway.stop()
            return 1

        try:
            result = await gateway.call_tool(args.name, arguments)
            output = []
            if hasattr(result, "content"):
                for content in result.content:
                    if isinstance(content, dict):
                        output.append(content)
                    else:
                        output.append({"type": "text", "text": str(content)})
            print(
                json.dumps(
                    {"content": output, "isError": getattr(result, "isError", False)}, indent=2
                )
            )
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            await gateway.stop()
            return 1
        await gateway.stop()

    asyncio.run(_call())
    return 0


def cmd_sample_config(args: argparse.Namespace) -> int:
    """Print sample config."""
    print(sample_config())
    return 0


if __name__ == "__main__":
    sys.exit(main())

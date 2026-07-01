"""Tests for MCP Gateway CLI."""

import pytest
import json

from mcp_gateway.cli import build_parser, main, cmd_sample_config


class TestParser:
    """Tests for CLI argument parsing."""

    def test_no_command(self):
        parser = build_parser()
        args = parser.parse_args([])
        assert args.command is None

    def test_start_command(self):
        parser = build_parser()
        args = parser.parse_args(["start", "--config", "myconfig.yaml"])
        assert args.command == "start"
        assert args.config == "myconfig.yaml"

    def test_start_default_config(self):
        parser = build_parser()
        args = parser.parse_args(["start"])
        assert args.config == "config.yaml"
        assert args.transport == "stdio"

    def test_call_command(self):
        parser = build_parser()
        args = parser.parse_args(
            [
                "call",
                "--config",
                "config.yaml",
                "--name",
                "test-tool",
                "--args",
                '{"key": "value"}',
            ]
        )
        assert args.command == "call"
        assert args.name == "test-tool"
        assert json.loads(args.args) == {"key": "value"}

    def test_list_servers_command(self):
        parser = build_parser()
        args = parser.parse_args(["list-servers"])
        assert args.command == "list-servers"

    def test_list_tools_command(self):
        parser = build_parser()
        args = parser.parse_args(["list-tools"])
        assert args.command == "list-tools"

    def test_sample_config_command(self):
        parser = build_parser()
        args = parser.parse_args(["sample-config"])
        assert args.command == "sample-config"

    def test_transport_options(self):
        parser = build_parser()
        args = parser.parse_args(["start", "--transport", "sse"])
        assert args.transport == "sse"


class TestMain:
    """Tests for main entry point."""

    def test_main_no_command_returns_1(self):
        assert main([]) == 1

    def test_main_sample_config_returns_0(self):
        assert main(["sample-config"]) == 0


class TestCmdSampleConfig:
    """Tests for sample config command."""

    def test_sample_config_output(self, capsys):
        result = cmd_sample_config(None)
        assert result == 0
        captured = capsys.readouterr()
        assert "servers:" in captured.out
        assert "github:" in captured.out.lower() or "name:" in captured.out.lower()


class TestCmdListServers:
    """Tests for list-servers command."""

    def test_list_servers_no_config(self):
        with pytest.raises(FileNotFoundError):
            main(["list-servers", "--config", "/nonexistent.yaml"])


class TestCmdListTools:
    """Tests for list-tools command."""

    def test_list_tools_no_config(self):
        with pytest.raises(FileNotFoundError):
            main(["list-tools", "--config", "/nonexistent.yaml"])


class TestCmdCall:
    """Tests for call command."""

    def test_call_no_config(self):
        with pytest.raises(FileNotFoundError):
            main(["call", "--config", "/nonexistent.yaml", "--name", "test"])

    def test_call_invalid_args(self):
        # Create a valid config file for testing
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("servers: []\n")
            cfg = f.name
        try:
            # With no servers, the gateway will raise RuntimeError
            with pytest.raises(RuntimeError, match="No servers connected"):
                main(
                    [
                        "call",
                        "--config",
                        cfg,
                        "--name",
                        "test",
                        "--args",
                        "not-json",
                    ]
                )
        finally:
            os.unlink(cfg)
